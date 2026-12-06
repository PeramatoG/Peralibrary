# Tests

Run `python -m unittest discover -s tests -v` from the repository root after installing the validation requirements. Current tests generate synthetic temporary payloads to exercise catalog and archive integrity; these are not standards-compliant reference assets. Future tests must cover XSD, glTF and semantic validation, safe XML parsing, interoperability and malformed regression inputs. Keep invalid fixtures out of public asset directories.
