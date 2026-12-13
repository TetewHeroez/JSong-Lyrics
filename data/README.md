# JLPT level data

`jlpt.json` contains estimated kanji levels and the positions of detected vocabulary and grammar patterns on each lyric line. The JLPT organizers do not publish official lists of kanji, vocabulary, or grammar by level for the current exam. [Official JLPT FAQ](https://www.jlpt.jp/e/faq/index.html)

The data comes from OpenJLPT and is distributed under CC BY-SA 4.0. OpenJLPT draws on Jonathan Waller's JLPT lists, EDRDG's JMdict and KANJIDIC2, and Tatoeba. Kotoba mode matches dictionary forms and readings, including spelling variants checked against JMdict. Bunpou mode matches a subset of OpenJLPT grammar patterns using word boundaries and grammatical roles. Unmatched text uses the default color. [OpenJLPT revision](https://github.com/evanclan/OpenJLPT/tree/0d1d3410bec90bd4098a7c72de820543cb4f707c) · [Source attribution](https://github.com/evanclan/OpenJLPT/blob/0d1d3410bec90bd4098a7c72de820543cb4f707c/NOTICE.md) · [CC BY-SA 4.0 license](https://creativecommons.org/licenses/by-sa/4.0/)

## Updating the annotations

Run these commands from the project root after adding or editing lyrics. The script uses Janome and JSON data from the OpenJLPT revision linked above. Annotation generation was tested with Python 3.11. [Janome documentation](https://mocobeta.github.io/janome/en/)

```sh
python -m pip install Janome==0.5.0
python -B scripts/build_jlpt.py
```

To use a local copy of the source data, run `python -B scripts/build_jlpt.py --source-dir <folder>`. The source folder should contain JSON files for each of `kanji`, `vocab`, and `grammar` at levels `n1` through `n5`, for example `grammar-n5.json`. The browser loads the generated annotations from `data/jlpt.json`.
