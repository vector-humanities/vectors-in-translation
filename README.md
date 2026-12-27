# Vectors in Translation

Articles by David M. Berry in vector translation, each shown beside the English, paragraph by paragraph, with its concepts and its corrections.

Site: https://vector-humanities.github.io/vectors-in-translation/

The translations are preliminary. They were made with the [vector translation kit](https://github.com/vector-humanities/vector-translation), an experimental set of methods using AI agents to make several attempts at a translation, with a corpus of published texts in each language to guide word choice. Each page says which version it shows and whether a speaker of the language has read it.

## Correcting a translation

On a reading page, choose a paragraph's number, then **Suggest a correction**. The paragraph opens for editing at the foot of the window, with a place for the reason and for a name to credit. **Send through GitHub** opens an issue with everything filled in (a GitHub account is needed for that step).

A workflow in this repository (`.github/workflows/correction.yml`, `tools/correction.py`) turns each such issue into a pull request that changes the one line it names. It refuses anything that is not a translation file of this site, a paragraph that has changed since the suggestion was written, and a suggestion that alters the paragraph's note calls or page marks.

Open suggestions are listed by translation at https://vector-humanities.github.io/vectors-in-translation/suggestions.html

The translation files are in `docs/<article>/<language>/translation/`, one paragraph to a line. The pages of the site are built from the working text, so an accepted correction is also applied there, and appears on the pages with the next version.

## What is here

- `docs/` is the site as published, with the texts: the English source, each translation, its literal version, its glossary and its PDF.
- `build.py` and `pages.py` build `docs/` from the working translation folders, which are not public. `assets/` holds the page styles and script, `glosses/` the article's own definitions of its concepts, `source/` the abstract and keywords of the published English.
- The design is the [Vector Humanities](https://vector-humanities.github.io/) stylesheet.

## Texts

- "Vector Theory: Epistemology, Political Economy, and Probabilistic Computation", *Philosophy & Technology* 39, article 149, 2026, https://doi.org/10.1007/s13347-026-01162-w. Norwegian Bokmål, Icelandic, French, German, Spanish, Brazilian and European Portuguese, and Turkish.
- "Synthetic media and computational capitalism: towards a critical theory of artificial intelligence", *AI & Society* 40, 2025, pp. 5257–5269, https://doi.org/10.1007/s00146-025-02265-2. Spanish so far.

The articles and their translations are licensed CC BY 4.0.
