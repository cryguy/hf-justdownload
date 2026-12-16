# hf-justdownload 🔁

[justdownload](https://github.com/cryguy/justdownload) as an `hf` command:
`hf download`, but it doesn't start over.

```sh
hf extensions install cryguy/hf-justdownload
hf justdownload meta-llama/Llama-3.2-1B-Instruct
```

It takes the same arguments as `hf download` and fills the same cache, so
you can swap one for the other. See the
[justdownload README](https://github.com/cryguy/justdownload#readme) for how
it works.

You need an `hf` that has the `hf extensions` command (a recent
`huggingface_hub`).

## 📦 What gets installed

`hf` installs this small Python package into its own environment. On first
use it downloads justdownload v0.1.0 for your system (about 7 MB) from the
[release](https://github.com/cryguy/justdownload/releases/tag/v0.1.0),
checks it against the sha256 pinned in `hf_justdownload.py`, and keeps it
next to the package. A file that doesn't match is never run.
`hf extensions update justdownload` brings the next pinned version.

## 🛠️ Hacking on it

PRs are welcome! 🙌 Run the tests with:

```sh
python -m unittest -v
```

A new justdownload release means a new `VERSION` and new `SHA256` values in
`hf_justdownload.py`, copied from the release's `SHA256SUMS`.

## 📄 License

Apache-2.0. See [LICENSE](LICENSE).
