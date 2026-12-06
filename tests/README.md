# Tests

Install dependencies as described in [validation](../tools/validation/README.md), then run:

```sh
python -m unittest discover -s tests -v
```

Tests generate original synthetic resources for catalog, archive, XSD and standalone glTF checks, including skins and multiple animation clips. Deliberately invalid cases stay outside the public catalog. These tests do not establish full interoperability or visual quality.
