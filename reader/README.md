# Documentation

Edit articles under `docs/en` and `docs/fa`. Activate a Python environment with `requirements-docs.txt` installed.

The [Developer Library](https://github.com/ardavanshamroshan/ardavanshamroshan.github.io/tree/main/template) owns the template, controls, typography and color palettes. Place both repositories side by side. From the library checkout, use Node 22 and Python 3 to build the current documentation.

```sh
npm ci
npm run build -- pydd
```

Review `dist/pydd/` before updating the static site on the existing `gh-pages` branch. The build does not publish.
