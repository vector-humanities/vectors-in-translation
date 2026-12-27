# Vectors in Translation

Articles by David M. Berry in vector translation, each shown beside the English, paragraph by paragraph, with its concepts and its corrections.

Site: https://vector-humanities.github.io/vectors-in-translation/

The translations are preliminary. They were made with the [vector translation kit](https://github.com/vector-humanities/vector-translation), an experimental set of methods using AI agents to make several attempts at a translation, with a corpus of published texts in each language to guide word choice. Each page says which version it shows and whether a speaker of the language has read it.

## Correcting a translation

Every paragraph on a reading page has two links.

- **Edit** opens the paragraph's line in the translation file in GitHub's editor. Saving it makes a pull request.
- **Comment** opens an issue with the paragraph's id and current wording filled in.

The translation files are in `docs/<article>/<language>/translation/`, one paragraph to a line. The literal version is in `literal/` beside it. A paragraph's id has the form `vt-nb-3.2`: article, language, section and paragraph.

Accepted corrections are applied to the working text and appear here with the next version.

## What is here

- `docs/` is the site as published, with the texts: the English source, each translation, its literal version, its glossary and its PDF.
- `build.py` and `pages.py` build `docs/` from the working translation folders, which are not public. `assets/` holds the page styles and script, `glosses/` the article's own definitions of its concepts, `source/` the abstract and keywords of the published English.
- The design is the [Vector Humanities](https://vector-humanities.github.io/) stylesheet.

## Texts

- "Vector Theory: Epistemology, Political Economy, and Probabilistic Computation", *Philosophy & Technology* 39, article 149, 2026, https://doi.org/10.1007/s13347-026-01162-w. Norwegian Bokmål, Icelandic, French, German, Spanish, Brazilian and European Portuguese, and Turkish.
- "Synthetic media and computational capitalism: towards a critical theory of artificial intelligence", *AI & Society* 40, 2025, pp. 5257–5269, https://doi.org/10.1007/s00146-025-02265-2. Spanish so far.

The articles and their translations are licensed CC BY 4.0.
