const vscode = require("vscode");
const cp = require("child_process");

function findClosingBrace(text, openIndex) {
  let depth = 0;
  let quote = null;
  for (let i = openIndex; i < text.length; i += 1) {
    const character = text[i];
    if (quote) {
      if (character === "\\") i += 1;
      else if (character === quote) quote = null;
      continue;
    }
    if (character === "#") {
      const newline = text.indexOf("\n", i);
      if (newline < 0) return -1;
      i = newline;
      continue;
    }
    if (character === "'" || character === '"') {
      quote = character;
      continue;
    }
    if (character === "{") depth += 1;
    else if (character === "}") {
      depth -= 1;
      if (depth === 0) return i;
    }
  }
  return -1;
}

function splitImportEntries(text) {
  const entries = [];
  let start = 0;
  let depth = 0;
  let quote = null;
  for (let i = 0; i < text.length; i += 1) {
    const character = text[i];
    if (quote) {
      if (character === "\\") i += 1;
      else if (character === quote) quote = null;
      continue;
    }
    if (character === "#") {
      const newline = text.indexOf("\n", i);
      if (newline < 0) break;
      i = newline;
      continue;
    }
    if (character === "'" || character === '"') quote = character;
    else if (character === "{") depth += 1;
    else if (character === "}") depth -= 1;
    else if (character === "," && depth === 0) {
      entries.push(text.slice(start, i).trim());
      start = i + 1;
    }
  }
  const finalEntry = text.slice(start).trim();
  if (finalEntry) entries.push(finalEntry);
  return entries;
}

function parseImportEntries(text) {
  return splitImportEntries(text).flatMap((entry) => {
    const cleanEntry = entry.replace(/#.*$/gm, "").trim();
    const group = cleanEntry.match(/^([A-Za-z_]\w*)\s*:\s*\{([\s\S]*)\}$/);
    if (group) {
      return [{ name: group[1], children: parseImportEntries(group[2]) }];
    }
    const leaf = cleanEntry.match(/^([A-Za-z_]\w*)(?:\s+as\s+([A-Za-z_]\w*))?$/);
    return leaf ? [{ name: leaf[1], alias: leaf[2], children: null }] : [];
  });
}

function moduleSourceAfter(text) {
  const uncommented = text.replace(/#.*$/gm, "");
  const match = uncommented.match(/\bfrom\s+(?:"([^"]+)"|'([^']+)'|([^\s#]+))/);
  return match && (match[1] || match[2] || match[3]);
}

function importBindings(document, position) {
  const source = document.getText(new vscode.Range(new vscode.Position(0, 0), position));
  const bindings = new Map();
  const importStart = /^\s*import\s*\{/gm;
  let startMatch;
  while ((startMatch = importStart.exec(source))) {
    const openIndex = source.indexOf("{", startMatch.index);
    const closeIndex = findClosingBrace(source, openIndex);
    if (closeIndex < 0) continue;
    const moduleName = moduleSourceAfter(source.slice(closeIndex + 1));
    if (!moduleName) continue;
    const entries = parseImportEntries(source.slice(openIndex + 1, closeIndex));
    const addBindings = (items, path = []) => {
      for (const item of items) {
        if (item.children) addBindings(item.children, path.concat(item.name));
        else bindings.set(item.alias || item.name, { module: moduleName, path: path.concat(item.name) });
      }
    };
    addBindings(entries);
    importStart.lastIndex = closeIndex + 1;
  }

  const moduleImport = /^\s*import\s+([A-Za-z_]\w*)(?:\s+as\s+([A-Za-z_]\w*))?\s+from\s+["']([^"']+)["']/gm;
  let moduleMatch;
  while ((moduleMatch = moduleImport.exec(source))) {
    bindings.set(moduleMatch[2] || moduleMatch[1], { module: moduleMatch[3], path: [] });
  }
  return bindings;
}

async function pythonCommand(document) {
  const configured = vscode.workspace.getConfiguration("pytung", document.uri).get("pythonPath");
  if (configured) return configured;
  const extension = vscode.extensions.getExtension("ms-python.python");
  if (extension) {
    try {
      const api = await extension.activate();
      const details = api.settings && api.settings.getExecutionDetails(document.uri);
      if (details && details.execCommand && details.execCommand.length) return details.execCommand[0];
    } catch (_) { /* Use PATH fallback when the Python extension is unavailable. */ }
  }
  return process.platform === "win32" ? "python" : "python3";
}

function askPython(command, module, path) {
  const script = [
    "import importlib,json,pkgutil,sys",
    "from types import ModuleType",
    "m=importlib.import_module(sys.argv[1])",
    "for p in json.loads(sys.argv[2]):",
    " if isinstance(m,ModuleType) and hasattr(m,'__path__'):",
    "  child=m.__name__+'.'+p",
    "  try: m=importlib.import_module(child)",
    "  except ModuleNotFoundError as e:",
    "   if e.name!=child: raise",
    "   m=getattr(m,p)",
    " else: m=getattr(m,p)",
    "names={n:('module' if isinstance(getattr(m,n,None),ModuleType) else 'value') for n in dir(m) if not n.startswith('_')}",
    "if isinstance(m,ModuleType) and hasattr(m,'__path__'):",
    " names.update((i.name,'module') for i in pkgutil.iter_modules(m.__path__))",
    "print(json.dumps([{'name':n,'kind':k} for n,k in sorted(names.items())]))"
  ].join("\n");
  return new Promise((resolve) => {
    const child = cp.spawn(command, ["-c", script, module, JSON.stringify(path)], { windowsHide: true });
    let output = "";
    child.stdout.on("data", (chunk) => { output += chunk.toString(); });
    child.on("error", () => resolve([]));
    child.on("close", (code) => {
      if (code !== 0) return resolve([]);
      try { resolve(JSON.parse(output)); } catch (_) { resolve([]); }
    });
  });
}

function currentImportContext(textBefore, textAfter) {
  const startPattern = /(?:^|\n)[ \t]*import\s*\{/g;
  let match;
  let lastMatch;
  while ((match = startPattern.exec(textBefore))) lastMatch = match;
  if (!lastMatch) return null;
  const moduleName = moduleSourceAfter(textAfter);
  if (!moduleName) return null;

  const openingBrace = lastMatch.index + lastMatch[0].lastIndexOf("{");
  const body = textBefore.slice(openingBrace + 1).replace(/#.*$/gm, "");
  const groups = [];
  const tokens = /([A-Za-z_]\w*)\s*:\s*\{|\}/g;
  let token;
  while ((token = tokens.exec(body))) {
    if (token[1]) groups.push(token[1]);
    else groups.pop();
  }
  const statement = textBefore.slice(lastMatch.index + lastMatch[0].length).replace(/#.*$/gm, "");
  const currentEntry = statement.slice(Math.max(statement.lastIndexOf(","), statement.lastIndexOf("{")) + 1);
  const prefix = currentEntry.trim().match(/[A-Za-z_]\w*$/)?.[0] || "";
  return { module: [moduleName, ...groups].join("."), path: [], prefix };
}

function activate(context) {
  const hasPyTungImport = (document) => {
    if (!document.fileName.endsWith(".py")) return false;
    return document.getText().split(/\r?\n/).some((line) =>
      /^\s*import\s*\{/.test(line) ||
      /^\s*import\s+[A-Za-z_]\w*(?:\s+as\s+[A-Za-z_]\w*)?\s+from\s+["']/.test(line)
    );
  };
  const switchToPyTung = (document) => {
    if (document.languageId === "python" && hasPyTungImport(document)) {
      vscode.languages.setTextDocumentLanguage(document, "pytung");
    }
  };
  for (const document of vscode.workspace.textDocuments) switchToPyTung(document);
  context.subscriptions.push(
    vscode.workspace.onDidOpenTextDocument(switchToPyTung),
    vscode.workspace.onDidChangeTextDocument((event) => switchToPyTung(event.document))
  );

  const provider = vscode.languages.registerCompletionItemProvider("pytung", {
    async provideCompletionItems(document, position) {
      const line = document.lineAt(position.line).text;
      const before = line.slice(0, position.character);
      const textBefore = document.getText(new vscode.Range(new vscode.Position(0, 0), position));
      const textAfter = document.getText(new vscode.Range(position, document.positionAt(document.getText().length)));
      let target = currentImportContext(textBefore, textAfter);

      if (!target) {
        const member = before.match(/\b([A-Za-z_]\w*)((?:\.[A-Za-z_]\w*)*)\.(\w*)$/);
        if (!member) return [];
        const binding = importBindings(document, new vscode.Position(position.line, 0)).get(member[1]);
        if (!binding) return [];
        target = {
          module: binding.module,
          path: binding.path.concat(member[2].split(".").filter(Boolean)),
          prefix: member[3]
        };
      }

      const command = await pythonCommand(document);
      const names = await askPython(command, target.module, target.path);
      return names.filter((item) => item.name.startsWith(target.prefix)).map((item) => {
        const kind = item.kind === "module" ? vscode.CompletionItemKind.Module : vscode.CompletionItemKind.Field;
        const completion = new vscode.CompletionItem(item.name, kind);
        completion.insertText = item.name;
        return completion;
      });
    }
  }, ".", ",", " ");
  context.subscriptions.push(provider);
}

function deactivate() {}
module.exports = { activate, deactivate };
