const vscode = require("vscode");
const cp = require("child_process");

function importBindings(document, beforeLine) {
  const bindings = new Map();
  for (let i = 0; i < beforeLine; i += 1) {
    const line = document.lineAt(i).text;
    const named = line.match(/^\s*import\s*\{([^}]*)\}\s*from\s*["']([^"']+)["']/);
    if (named) {
      for (const entry of named[1].split(",")) {
        const match = entry.trim().match(/^([A-Za-z_]\w*)(?:\s+as\s+([A-Za-z_]\w*))?$/);
        if (match) bindings.set(match[2] || match[1], { module: named[2], attrs: [match[1]] });
      }
      continue;
    }
    const module = line.match(/^\s*import\s+([A-Za-z_]\w*)(?:\s+as\s+([A-Za-z_]\w*))?\s+from\s+["']([^"']+)["']/);
    if (module) bindings.set(module[2] || module[1], { module: module[3], attrs: [] });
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

function askPython(command, module, attrs) {
  return new Promise((resolve) => {
    const child = cp.spawn(command, ["-c", "import importlib,json,sys; m=importlib.import_module(sys.argv[1]);\nfor p in sys.argv[2:]: m=getattr(m,p);\nprint(json.dumps([{'name':n,'kind':'module' if hasattr(getattr(m,n,None),'__spec__') else 'value'} for n in dir(m) if not n.startswith('_')]))", module, ...attrs], { windowsHide: true });
    let output = "";
    child.stdout.on("data", (chunk) => { output += chunk.toString(); });
    child.on("error", () => resolve([]));
    child.on("close", (code) => {
      if (code !== 0) return resolve([]);
      try { resolve(JSON.parse(output)); } catch (_) { resolve([]); }
    });
  });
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
      let moduleName;
      let attrs = [];
      let prefix = "";
      const textBefore = document.getText(new vscode.Range(new vscode.Position(0, 0), position));
      const openBrace = textBefore.match(/(?:^|\n)[ \t]*import\s*\{([\s\S]*)$/);
      if (openBrace) {
        const textAfter = document.getText(new vscode.Range(position, document.positionAt(document.getText().length)));
        const from = textAfter.match(/\bfrom\s*["']([^"']+)["']/);
        if (from) {
          moduleName = from[1];
          prefix = before.slice(before.lastIndexOf(",") + 1).trim().match(/[A-Za-z_]\w*$/)?.[0] || "";
        }
      }
      if (!moduleName) {
        const member = before.match(/\b([A-Za-z_]\w*)((?:\.[A-Za-z_]\w*)*)\.(\w*)$/);
        if (member) {
          const binding = importBindings(document, position.line).get(member[1]);
          if (!binding) return [];
          moduleName = binding.module;
          attrs = binding.attrs.concat(member[2].split(".").filter(Boolean));
          prefix = member[3];
        }
      }
      if (!moduleName) return [];
      const command = await pythonCommand(document);
      const names = await askPython(command, moduleName, attrs);
      return names.filter((item) => item.name.startsWith(prefix)).map((item) => {
        const completion = new vscode.CompletionItem(item.name, item.kind === "module" ? vscode.CompletionItemKind.Module : vscode.CompletionItemKind.Field);
        completion.insertText = item.name;
        return completion;
      });
    }
  }, ".", ",", " ");
  context.subscriptions.push(provider);
}

function deactivate() {}
module.exports = { activate, deactivate };
