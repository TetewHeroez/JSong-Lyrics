"""Match a selection of OpenJLPT grammar points using Janome token boundaries."""

from collections import defaultdict


PARTICLES = {
    'は': ('助詞,係助詞,', 'wa'),
    'が': ('助詞,格助詞,', 'ga-subject'),
    'を': ('助詞,格助詞,', 'o'),
    'へ': ('助詞,格助詞,', 'e'),
    'の': ('助詞,連体化,', 'no'),
    'も': ('助詞,係助詞,', 'mo'),
    'から': ('助詞,接続助詞,', 'kara-reason'),
    'まで': ('助詞,副助詞,', 'made'),
    'だけ': ('助詞,副助詞,', 'dake'),
    'ので': ('助詞,接続助詞,', 'node'),
    'のに': ('助詞,接続助詞,', 'noni-although'),
    'けど': ('助詞,接続助詞,', 'kedo-keredomo'),
    'けれど': ('助詞,接続助詞,', 'kedo-keredomo'),
    'けれども': ('助詞,接続助詞,', 'kedo-keredomo'),
    'ばかり': ('助詞,副助詞,', 'bakari'),
    'さえ': ('助詞,係助詞,', 'sae'),
    'こそ': ('助詞,係助詞,', 'koso'),
    'ほど': ('助詞,副助詞,', 'hodo'),
    'なんか': ('助詞,副助詞,', 'nanka-nante'),
    'なんて': ('助詞,副助詞,', 'nanka-nante'),
    'すら': ('助詞,係助詞,', 'sura'),
}

AUXILIARY_VERBS = {
    'いる': 'te-iru',
    '居る': 'te-iru',
    'いく': 'te-iku',
    '行く': 'te-iku',
    'くる': 'te-kuru',
    '来る': 'te-kuru',
    'くれる': 'te-kureru',
    'あげる': 'te-ageru',
    'もらう': 'te-morau',
    'しまう': 'te-shimau-chau',
    'おく': 'te-oku',
    'みる': 'te-miru',
    'ある': 'te-aru',
}

# A complete expression that starts on a token boundary can override shorter
# particles and suffixes inside it. The tag checks are separate from its level.
PHRASES = {
    'かもしれない': ('助詞,', 'kamo-shirenai'),
    'かも知れない': ('助詞,', 'kamo-shirenai'),
    'とともに': ('助詞,', 'to-tomo-ni'),
    'と共に': ('助詞,', 'to-tomo-ni'),
    'はずがない': ('名詞,非自立,', 'hazu-ga-nai'),
    'はずもない': ('名詞,非自立,', 'hazu-ga-nai'),
    'に違いない': ('助詞,', 'ni-chigai-nai'),
    'にちがいない': ('助詞,', 'ni-chigai-nai'),
    'わけがない': ('名詞,非自立,', 'wake-ga-nai'),
    'わけではない': ('名詞,非自立,', 'wake-de-wa-nai'),
    'わけじゃない': ('名詞,非自立,', 'wake-de-wa-nai'),
    'どころか': ('助詞,', 'dokoro-ka'),
    'にもかかわらず': ('助詞,', 'ni-mo-kakawarazu'),
    'ないかぎり': ('助動詞,', 'nai-kagiri'),
    'ない限り': ('助動詞,', 'nai-kagiri'),
    'ならでは': ('名詞,接尾,', 'nara-de-wa'),
    'とはいえ': ('助詞,', 'to-wa-ie'),
    'だけでなく': ('助詞,副助詞,', 'dake-de-naku'),
    'ばかりでなく': ('助詞,副助詞,', 'bakari-de-naku'),
    'じゃない': ('助詞,副助詞,', 'de-wa-arimasen-ja-nai'),
    'ではありません': ('助動詞,', 'de-wa-arimasen-ja-nai'),
}


def has_tag(token, prefix):
    return token is not None and token.part_of_speech.startswith(prefix)


def has_form(token, form):
    return token is not None and token.base_form == form


def after_verb(token):
    return has_tag(token, ('動詞,', '助動詞,'))


def neighboring_tokens(tokens, index):
    """Read the immediate neighbors only, keeping spaces and punctuation as boundaries."""
    _, start, end, _ = tokens[index]
    previous = tokens[index - 1][0] if index > 0 and tokens[index - 1][2] == start else None
    following = tokens[index + 1][0] if index + 1 < len(tokens) and tokens[index + 1][1] == end else None
    return previous, following


def auxiliary_end(tokens, index):
    """Include inflected tails such as the た in ていた."""
    end = tokens[index][2]
    for token, left, right, _ in tokens[index + 1:]:
        if (
            left != end
            or not has_tag(token, '助動詞,')
            or token.base_form not in {'た', 'だ', 'ない', 'ます', 'う', 'ぬ'}
            or (token.base_form == 'だ' and token.infl_type != '特殊・タ')
            or token.infl_form == '仮定形'
        ):
            break
        end = right
    return end


def connecting_grammar(tokens, index, previous, following):
    token, start, end, _ = tokens[index]
    if not (after_verb(previous) or has_tag(previous, '形容詞,')):
        return

    if after_verb(previous) and has_tag(token, '動詞,非自立,') and token.base_form in {'てる', 'でる', 'ちゃう', 'じゃう'}:
        grammar_id = 'te-iru' if token.base_form in {'てる', 'でる'} else 'te-shimau-chau'
        yield start, auxiliary_end(tokens, index), grammar_id

    if token.surface not in {'て', 'で'} or not has_tag(token, '助詞,接続助詞,'):
        return

    if after_verb(previous) and has_tag(following, '動詞,非自立,') and following.base_form in AUXILIARY_VERBS:
        yield start, auxiliary_end(tokens, index + 1), AUXILIARY_VERBS[following.base_form]
    if has_form(following, 'ほしい') or has_form(following, '欲しい'):
        yield start, auxiliary_end(tokens, index + 1), 'te-hoshii'

    if has_tag(following, '助詞,'):
        if following.surface == 'から':
            yield start, tokens[index + 1][2], 'te-kara'
        elif following.surface == 'も':
            yield start, tokens[index + 1][2], 'te-mo-de-mo'
        elif following.surface == 'こそ':
            yield start, tokens[index + 1][2], 'te-koso'


def suffix_grammar(tokens, index, previous, following):
    token, start, end, _ = tokens[index]
    if has_tag(token, '助動詞,'):
        if token.base_form == 'たい':
            yield start, auxiliary_end(tokens, index), 'tai'
        if token.surface == 'なら' and token.base_form == 'だ':
            yield start, end, 'nara'
        if token.infl_type == '特殊・タ':
            if token.surface in {'たら', 'だら'}:
                left = tokens[index - 1][1] if has_tag(previous, '助動詞,') and previous.surface == 'だっ' else start
                yield left, end, 'tara'
            elif token.surface in {'た', 'だ'}:
                yield start, end, 'ta'
        if token.base_form == 'ない':
            yield start, auxiliary_end(tokens, index), 'nai'
        if token.surface in {'だろ', 'だろう'} and token.base_form == 'だ':
            yield start, auxiliary_end(tokens, index), 'darou'
        if token.base_form == 'べし' and token.surface == 'べき' and has_tag(previous, '動詞,'):
            yield start, end, 'beki-da-beki-de-wa-nai'
        if token.surface == 'ず' and token.base_form == 'ぬ' and has_tag(following, '助詞,'):
            if following.surface in {'に', 'とも'}:
                grammar_id = 'zu-ni' if following.surface == 'に' else 'zu-tomo'
                yield start, tokens[index + 1][2], grammar_id
        if token.base_form == 'ない':
            if token.surface == 'なきゃ':
                yield start, end, 'nakereba-naranai-nakute-wa-ikenai'
            if has_tag(following, '助詞,接続助詞,'):
                if token.surface == 'なく' and following.surface == 'ちゃ':
                    yield start, tokens[index + 1][2], 'nai-to-ikenai-nakucha'
                if token.surface == 'ない' and following.surface == 'で':
                    yield start, tokens[index + 1][2], 'naide'

    if has_tag(token, '助詞,接続助詞,'):
        if token.surface == 'ながら' and has_tag(previous, '動詞,'):
            if has_tag(following, '助詞,係助詞,') and following.surface == 'も':
                yield start, tokens[index + 1][2], 'nagara-mo'
            else:
                yield start, end, 'nagara'
        if token.surface == 'ば' and previous is not None and previous.infl_form == '仮定形':
            yield start, end, 'ba'
        if token.surface == 'つつ' and has_tag(previous, '動詞,') and previous.infl_form == '連用形':
            right = tokens[index + 1][2] if has_form(following, 'も') else end
            yield start, right, 'tsutsu-tsutsu-mo'
    if token.surface == 'だらけ' and has_tag(token, '名詞,接尾,'):
        yield start, end, 'darake'
    if token.surface == 'まま' and has_tag(token, '名詞,非自立,'):
        yield start, end, 'mama'
    if token.surface in {'そのまま', 'このまま', 'あのまま'} and has_tag(token, '副詞,'):
        yield end - 2, end, 'mama'
    if token.surface == 'みたい' and has_tag(token, '名詞,非自立,'):
        right = tokens[index + 1][2] if following is not None and following.surface in {'な', 'に'} else end
        yield start, right, 'mitai'
    if token.surface == 'きり' and has_tag(token, '名詞,非自立,') and has_tag(previous, '名詞,'):
        yield start, end, 'kiri'
    if token.surface in {'かぎり', '限り'} and has_tag(token, '名詞,非自立,') and after_verb(previous):
        yield start, end, 'kagiri'
    if token.surface == '次第' and has_tag(token, '名詞,') and has_tag(previous, '名詞,'):
        if has_tag(following, '助動詞,') and following.base_form in {'だ', 'です'}:
            yield start, auxiliary_end(tokens, index + 1), 'shidai-da-shidai-de'
    if token.base_form == 'すぎる' and has_tag(token, '動詞,非自立,') and has_tag(previous, ('動詞,', '形容詞,')):
        yield start, auxiliary_end(tokens, index), 'sugiru'


def phrase_grammar(text, tokens, index, previous, following, ends):
    token, start, end, _ = tokens[index]
    for phrase, (tag, grammar_id) in PHRASES.items():
        right = start + len(phrase)
        if right in ends and has_tag(token, tag) and text.startswith(phrase, start):
            yield start, right, grammar_id

    if token.surface == 'よう' and has_tag(token, '名詞,非自立,') and following is not None:
        right = tokens[index + 1][2]
        if following.surface == 'な' or (following.surface == 'に' and has_form(previous, 'の')):
            yield start, right, 'you-na-you-ni-like'
        elif has_tag(following, '助動詞,') and following.base_form in {'だ', 'です'}:
            yield start, auxiliary_end(tokens, index + 1), 'you-da'
        elif following.surface == 'に' and after_verb(previous):
            if has_form(previous, 'ます'):
                yield tokens[index - 1][1], right, 'masu-you-ni'
            elif has_form(previous, 'ない'):
                yield start, right, 'you-ni'

    if token.surface in {'ため', '為'} and has_tag(token, '名詞,非自立,') and has_form(following, 'に'):
        yield start, tokens[index + 1][2], 'tame-ni'

    if token.surface == 'もの' and has_tag(token, '名詞,非自立,') and has_form(following, 'か'):
        right = tokens[index + 1][2]
        if has_tag(previous, ('動詞,', '形容詞,', '助動詞,')) and text[right:].strip() in {'', '？', '?', '。', '！', '!'}:
            yield start, right, 'mono-ka'

    # A degree question signals concessive たところで rather than a literal place.
    if token.infl_type == '特殊・タ' and token.surface in {'た', 'だ'} and (
        'どれだけ' in text[:start] or 'いくら' in text[:start]
    ):
        for tail in ('ところで', '所で'):
            right = end + len(tail)
            if right in ends and text.startswith(tail, end):
                yield start, right, 'ta-tokoro-de'

    if token.surface == 'に' and has_tag(token, '助詞,') and has_form(following, 'なる'):
        if has_tag(previous, '名詞,') and not has_tag(previous, '名詞,非自立,'):
            yield start, auxiliary_end(tokens, index + 1), 'ku-naru-ni-naru'
    elif has_tag(token, '形容詞,') and token.surface.endswith('く') and has_form(following, 'なる'):
        yield end - 1, auxiliary_end(tokens, index + 1), 'ku-naru-ni-naru'

    if token.surface in {'て', 'で'} and has_tag(token, '助詞,接続助詞,') and (
        after_verb(previous) or has_tag(previous, '形容詞,')
    ):
        for tail, grammar_id in (
            ('もいい', 'te-mo-ii'),
            ('も良い', 'te-mo-ii'),
            ('はいけない', 'te-wa-ikenai'),
            ('ならない', 'te-naranai'),
            ('たまらない', 'te-tamaranai'),
        ):
            right = end + len(tail)
            if right in ends and text.startswith(tail, end):
                if tail in {'もいい', 'も良い'} and has_form(previous, 'ない') and previous.surface == 'なく':
                    yield tokens[index - 1][1], right, 'nakute-mo-ii'
                yield start, right, grammar_id

    if token.surface == 'しか' and has_tag(token, '助詞,係助詞,') and has_form(following, 'ない'):
        grammar_id = 'shika-nai-no-choice' if has_tag(previous, '動詞,') else 'shika-nai'
        yield start, tokens[index + 1][2], grammar_id


def build_grammar_matcher(grammar_rows):
    """Return a matcher that yields non-overlapping, zero-based text ranges."""
    levels = defaultdict(set)
    for row in grammar_rows:
        levels[row['id']].add(row['level'])

    def match(text, tokens):
        ends = {end for _, _, end, _ in tokens}
        candidates = []
        for index, (token, start, end, _) in enumerate(tokens):
            previous, following = neighboring_tokens(tokens, index)
            if token.surface in PARTICLES:
                tag, grammar_id = PARTICLES[token.surface]
                if has_tag(token, tag):
                    candidates.append((start, end, grammar_id))
            candidates.extend(connecting_grammar(tokens, index, previous, following))
            candidates.extend(suffix_grammar(tokens, index, previous, following))
            candidates.extend(phrase_grammar(text, tokens, index, previous, following, ends))

        # Prefer complete patterns such as てもいい to a particle inside them.
        occupied = set()
        matches = []
        for start, end, grammar_id in sorted(candidates, key=lambda item: (item[0] - item[1], item[0])):
            covered = range(start, end)
            if len(levels[grammar_id]) == 1 and occupied.isdisjoint(covered):
                matches.append((start, end, next(iter(levels[grammar_id]))))
                occupied.update(covered)
        return sorted(matches)

    return match
