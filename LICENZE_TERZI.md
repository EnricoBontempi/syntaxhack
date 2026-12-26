# Third-party code, data and licences

## Code reused from Lazarus

Parts of this project are adapted from [Lazarus](https://github.com/EnricoBontempi/lazarus), commit `83c029e`, released under the MIT License:

> Copyright (c) 2026 The LAZARUS authors
>
> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

The README lists which pieces were reused.

## Data sources

| Source | Licence of the data | Use |
|---|---|---|
| [OpenAlex](https://openalex.org) | CC0 | Papers and theses |
| [HAL](https://hal.science) | Open metadata; abstracts belong to their authors | French theses |
| [theses.fr](https://theses.fr) | Etalab 2.0 | Theses in progress |
| [arXiv](https://arxiv.org) | Metadata CC0; each paper has its own licence | Full text, short quotations only |

Dossiers quote short extracts with a link to the source. No source data is stored in this repository.

## Libraries

Python and JavaScript dependencies are listed with exact versions in `uv.lock` and `web/package-lock.json`. The interface ships two open-source typefaces, Archivo and JetBrains Mono (SIL Open Font License 1.1); each licence is included in its npm package.
