# Website maintenance

The documentation website is built with MkDocs Material. Markdown files in
`docs/` are the source; `mkdocs.yml` defines the theme, search, and navigation.

## Preview locally

Install PyTung and the documentation extra in a virtual environment:

```console
python -m pip install -e ".[docs]"
mkdocs serve
```

MkDocs prints a local preview address and rebuilds pages as you edit them.

## Build the static site

```console
mkdocs build --strict
```

The finished static site is written to `site/`. You can serve that folder with
any static web host. The `site/` directory is ignored by Git intentionally:
Vercel runs the MkDocs build from the tracked source files during deployment,
then publishes the generated `site/` directory as the output.

The build publishes `sitemap.xml`, `robots.txt`, and `llms.txt` at the site
root. The sitemap helps search crawlers discover documentation pages. The
`llms.txt` file is a curated map for tools that choose to read it; it does not
replace public, crawlable pages or guarantee that an AI service will use them.

## Publish to GitHub Pages

After adding the repository's GitHub remote and configuring GitHub Pages for
the `gh-pages` branch, publish with:

```console
mkdocs gh-deploy
```

This command builds the site and pushes the generated files to the remote
`gh-pages` branch. It requires write access to that repository. See the
[MkDocs deployment guide](https://www.mkdocs.org/user-guide/deploying-your-docs/)
for other hosting providers and deployment workflows.

## Deploy to Vercel

The repository includes `vercel.json` with the `Other` preset, `uv` dependency
installation, strict build command, and `site/` output directory. Vercel
represents its `Other` preset as `null` in `vercel.json`.

1. Push this repository to GitHub, GitLab, or Bitbucket.
2. In Vercel, choose **Add New → Project** and import the repository.
3. Set the Root Directory to the repository root (`./`), where `pyproject.toml`,
   `mkdocs.yml`, and `vercel.json` live. Do not select the `docs/` subdirectory.
4. Select the **Other** framework preset if Vercel has not selected it from
   `vercel.json`.
5. Deploy. Vercel installs the `docs` extra in the project's uv environment,
   builds the documentation, and serves the generated `site/` files.

Vercel creates deployments from Git pushes; the production branch publishes
the production site and other branches can be used for preview deployments.
The exact Build and Output Directory settings are defined in `vercel.json`.
See [Vercel's static build configuration](https://vercel.com/docs/project-configuration/vercel-json)
and [Git deployments](https://vercel.com/docs/deployments/git) for dashboard
details.

## Edit navigation and pages

- Add or reorder pages under `nav` in `mkdocs.yml`.
- Keep page source in `docs/` and use relative Markdown links between pages.
- Run `mkdocs build --strict` before publishing to catch broken links and
  configuration warnings.
