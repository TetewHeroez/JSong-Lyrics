"""Build the static JLPT annotations from a pinned OpenJLPT snapshot."""

import argparse
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path
from urllib.request import urlopen

from janome.tokenizer import Tokenizer

from jlpt_grammar import build_grammar_matcher


ROOT = Path(__file__).resolve().parents[1]
SOURCE = (
    'https://raw.githubusercontent.com/evanclan/OpenJLPT/'
    '0d1d3410bec90bd4098a7c72de820543cb4f707c/data/json'
)
KANA = re.compile(r'[ぁ-ゖゝゞァ-ヺー-ヾ]*')
KATAKANA_TO_HIRAGANA = str.maketrans({
    chr(code): chr(code - 0x60) for code in range(0x30A1, 0x30F7)
})
# Spellings verified against JMdict, keyed by entry and reading.
VOCABULARY_VARIANTS = {
    (1451750, 'おなじ'): ('おなじ',),
    (1576150, 'ひとり'): ('ひとり',),
    (1591330, 'きづく'): ('気づく',),
    (1591900, 'きれい'): ('綺麗', 'キレイ'),
    (1606560, 'わかる'): ('わかる',),
}


def reading_key(text):
    return unicodedata.normalize('NFKC', text).translate(KATAKANA_TO_HIRAGANA)


def load_rows(kind, source_dir):
    for level in range(1, 6):
        if source_dir is not None:
            with (source_dir / f'{kind}-n{level}.json').open(encoding='utf-8') as file:
                yield from json.load(file)
        else:
            with urlopen(f'{SOURCE}/{kind}/n{level}.json', timeout=30) as response:
                yield from json.load(response)


def load_levels(source_dir):
    kanji = {row['character']: row['level'] for row in load_rows('kanji', source_dir)}
    levels_by_entry = defaultdict(lambda: defaultdict(dict))
    for row in load_rows('vocab', source_dir):
        jmdict_id = row.get('jmdict_id')
        entry_id = jmdict_id or row['id']
        level = row['level']
        for reading in [row['reading'], *row.get('other_readings', [])]:
            reading = reading_key(reading)
            variants = VOCABULARY_VARIANTS.get((jmdict_id, reading), ())
            for form in [row['word'], *row.get('other_forms', []), *variants]:
                entries = levels_by_entry[form][reading]
                # Use the earliest study level for duplicate records of the same entry.
                entries[entry_id] = max(entries.get(entry_id, level), level)
    vocabulary = {
        form: {reading: set(entries.values()) for reading, entries in readings.items()}
        for form, readings in levels_by_entry.items()
    }
    return kanji, vocabulary


def furigana_reading(text, start, end, ruby_spans):
    """Read a range when all its kanji have complete authored furigana."""
    parts = []
    cursor = start
    for left, right, ruby in ruby_spans:
        if right <= start or left >= end:
            continue
        kana = text[cursor:left]
        if left < start or right > end or not KANA.fullmatch(kana):
            return None
        parts.extend((kana, ruby))
        cursor = right

    remainder = text[cursor:end]
    if not KANA.fullmatch(remainder):
        return None
    return reading_key(''.join([*parts, remainder]))


def dictionary_reading(token, surface_reading):
    if token.base_form == token.surface:
        return surface_reading
    if token.infl_type.startswith('カ変'):
        return 'くる'
    if token.infl_type.startswith('サ変') and token.base_form == 'する':
        return 'する'

    # Preserve the reading of the shared stem and restore the dictionary ending.
    prefix_length = 0
    for surface_char, base_char in zip(token.surface, token.base_form):
        if surface_char != base_char:
            break
        prefix_length += 1
    ending = token.surface[prefix_length:]
    base_ending = token.base_form[prefix_length:]
    if not KANA.fullmatch(ending) or not KANA.fullmatch(base_ending):
        return None
    ending = reading_key(ending)
    if surface_reading.endswith(ending):
        stem = surface_reading[:-len(ending)] if ending else surface_reading
        return stem + reading_key(base_ending)
    return None


def match_level(vocabulary, spelling, reading):
    levels = vocabulary.get(spelling, {}).get(reading, ())
    return next(iter(levels)) if len(levels) == 1 else None


def tokenize_line(text, ruby_spans, tokenizer):
    tokens = []
    cursor = 0
    for token in tokenizer.tokenize(text):
        start = text.index(token.surface, cursor)
        if text[cursor:start].strip():
            raise ValueError(f'Tokenizer skipped text in {text!r}')
        end = start + len(token.surface)
        reading = furigana_reading(text, start, end, ruby_spans)
        if token.reading != '*':
            tokenizer_reading = reading_key(token.reading)
            if reading is None:
                reading = tokenizer_reading
            elif reading == tokenizer_reading * 2:
                # Some songs attach the full reading to both characters of a word.
                readings = [reading_key(ruby) for left, right, ruby in ruby_spans if start <= left and right <= end]
                if readings == [tokenizer_reading, tokenizer_reading]:
                    reading = tokenizer_reading
        tokens.append((token, start, end, reading))
        cursor = end
    if text[cursor:].strip():
        raise ValueError(f'Tokenizer skipped trailing text in {text!r}')
    return tokens


def match_noun_compound(text, tokens, start_index, vocabulary, ruby_spans):
    _, start, end, reading = tokens[start_index]
    best_match = None
    for index in range(start_index + 1, len(tokens)):
        token, left, right, next_reading = tokens[index]
        if left != end or not token.part_of_speech.startswith('名詞,'):
            break
        end = right
        reading = reading + next_reading if reading is not None and next_reading is not None else None
        spelling = text[start:end]
        if spelling in vocabulary:
            full_reading = furigana_reading(text, start, end, ruby_spans) or reading
            level = match_level(vocabulary, spelling, full_reading)
            if level:
                best_match = (index + 1, end, level)
    return best_match


def conjugation_end(tokens, index, end):
    while index < len(tokens):
        token, start, right, _ = tokens[index]
        if start != end:
            break
        if token.part_of_speech.startswith('助動詞,'):
            end = right
            index += 1
            continue
        connection = token.part_of_speech.startswith('助詞,接続助詞,')
        contraction = token.part_of_speech.startswith('動詞,非自立,') and token.base_form in {'てる', 'でる'}
        if token.surface in {'て', 'で'} and (connection or contraction):
            return index + 1, right
        break
    return index, end


def match_words(text, tokens, vocabulary, ruby_spans):
    ranges = []
    index = 0
    while index < len(tokens):
        token, start, end, reading = tokens[index]
        part, kind, *_ = token.part_of_speech.split(',')
        if part in {'助詞', '助動詞', '記号', 'フィラー'} or kind in {'非自立', '接尾', '固有名詞'}:
            index += 1
            continue

        compound = match_noun_compound(text, tokens, index, vocabulary, ruby_spans) if part == '名詞' else None
        if compound:
            index, end, level = compound
        else:
            index += 1
            level = match_level(vocabulary, token.base_form, dictionary_reading(token, reading)) if reading else None
            if level and part in {'動詞', '形容詞'} and token.infl_form != '基本形':
                index, end = conjugation_end(tokens, index, end)

        if level:
            ranges.append((start, end, level))
    return ranges


def annotate_line(segments, vocabulary, tokenizer, match_grammar):
    text = ''.join(segment['text'] for segment in segments)
    ruby_spans = []
    position = 0
    for segment in segments:
        end = position + len(segment['text'])
        if segment.get('ruby'):
            ruby_spans.append((position, end, segment['ruby']))
        position = end

    # Python indexes Unicode code points. JavaScript indexes UTF-16 code units.
    offsets = [0]
    for character in text:
        offsets.append(offsets[-1] + (2 if ord(character) > 0xFFFF else 1))

    tokens = tokenize_line(text, ruby_spans, tokenizer)
    return [
        [[offsets[start], offsets[end], level, text[start:end]] for start, end, level in ranges]
        for ranges in (match_words(text, tokens, vocabulary, ruby_spans), match_grammar(text, tokens))
    ]


def annotate_song(song, vocabulary, tokenizer, match_grammar):
    words = []
    grammar = []
    for line in song['lines']:
        if line.get('empty'):
            word_ranges, grammar_ranges = [], []
        else:
            word_ranges, grammar_ranges = annotate_line(line['segments'], vocabulary, tokenizer, match_grammar)
        words.append(word_ranges)
        grammar.append(grammar_ranges)
    return words, grammar


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-dir', type=Path, help='optional local copy of the OpenJLPT JSON files')
    args = parser.parse_args()

    kanji, vocabulary = load_levels(args.source_dir)
    tokenizer = Tokenizer()
    match_grammar = build_grammar_matcher(load_rows('grammar', args.source_dir))
    words = {}
    grammar = {}
    songs = json.loads((ROOT / 'index.json').read_text(encoding='utf-8'))
    for song in songs:
        lyrics_file = song.get('file')
        if not lyrics_file:
            continue
        lyrics = json.loads((ROOT / lyrics_file).read_text(encoding='utf-8'))
        words[song['id']], grammar[song['id']] = annotate_song(lyrics, vocabulary, tokenizer, match_grammar)

    output = ROOT / 'data' / 'jlpt.json'
    output.parent.mkdir(exist_ok=True)
    data = {'kanji': kanji, 'words': words, 'grammar': grammar}
    output.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
