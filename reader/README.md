# Package documentation

Use Node 22 and Python 3. Run these commands from the repository root
with a Python virtual environment active.

```sh
python3 -m pip install -r requirements-docs.txt
npm ci --prefix reader
npm run build --prefix reader
```

Edit articles under `docs/en` and `docs/fa`. Add new pages to the sidebar in
`reader/book.mjs` as well as the MkDocs navigation. MkDocs builds the package
index and supplies the existing heading IDs. VitePress renders the articles
at their original URLs. Publish the completed `site/` to `gh-pages` with
`.nojekyll`. Running MkDocs alone will omit the shared reader.

The reader imports the navigation, controls, typography, direction handling
and styles from the AI Skills revision pinned in `package.json`. Update
that revision and the lockfile together across the three package readers.
The package tabs and article slots live in `.vitepress/theme/Layout.vue`.
