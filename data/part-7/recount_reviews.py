"""Recount the second half of part 7 from its tables: thirty reviews by one model, fifteen on 2.0.4 and fifteen on 2.0.6.

readings.tsv  one row per review: reading, tree (a is 2.0.4, b is 2.0.6), pair (1 to 15), split (yes: a stop of ours came between the two reviews of
              the pair), end (whole, cut by the time, stopped by the provider's filter)
new_cases.tsv one row per case and claim, only cases that exit 1 on their own tree: reading, file, claim, exit_2_0_4, exit_2_0_6 (0, 1 or error)
claims.tsv    claim, where (one of the 50 candidates of part 6: list; none of them: outside), known (yes: already on our private list), what
new_votes.tsv tree, judge, session, claim, kind (found; false: a behaviour that the README states; promise: one whose words changed and whose code did not),
              vote (yes, no, unsure), word (silent, lost, loud or -)
outcomes.tsv  the first half: what became of each of the 50

A judge accepts a claim with at least two yes in its three sessions, and calls it serious when at least two say silent or lost. Each claim is judged on the
tree where it was found. A judge that accepts two of the four false claims of a tree does not count there. The rule, written before any review was
made: a two-sided exact permutation test on the accepted defects of each review, fifteen numbers against fifteen, 0.05. Both judges must say it.

    python3 data/part-7/recount_reviews.py        expected output: data/part-7/recount_reviews_output.txt        (standard library only)
"""
import csv, os, sys
from collections import Counter

HERE = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
KIMI, GEMINI = 'k3.1-pro', 'gemini-helium-high'
SIDE = {'a': '2.0.4', 'b': '2.0.6'}


def table(name):
    with open(os.path.join(HERE, name), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


def share(a, b):
    """The part of all the ways to call len(b) of these whole numbers `b` whose two means are at least as far apart as these. Exact."""
    values, n, k = a + b, len(a + b), len(b)
    low = min(values); values = [v - low for v in values]; total = sum(values)
    ways = [1] + [0] * k                         # ways[j]: 64 bits for each sum, how many choices of j numbers give it
    for v in values:
        for j in range(k, 0, -1): ways[j] += ways[j - 1] << (64 * v)
    far = abs(n * sum(values[len(a):]) - k * total)
    counts = [(ways[k] >> (64 * s)) & (2 ** 64 - 1) for s in range(total + 1)] if total < 4000 else slots(ways[k], total)
    return sum(c for s, c in enumerate(counts) if abs(n * s - k * total) >= far) / sum(counts)


def slots(x, total):
    raw = x.to_bytes(8 * (total + 1), 'little')
    return [int.from_bytes(raw[i:i + 8], 'little') for i in range(0, len(raw), 8)]


def interval(a, b):
    """The differences of the means (b minus a) that the same test does not exclude, in steps of 0.05."""
    def kept(m): return share([20 * v for v in a], [20 * v - m for v in b]) > 0.05
    d = round(20 * (sum(b) / len(b) - sum(a) / len(a)))
    lo = hi = d
    while kept(lo - 1): lo -= 1
    while kept(hi + 1): hi += 1
    return lo / 20, hi / 20


def side(a, b):
    p = share(a, b)
    return 'none' if p > 0.05 else 'fewer' if sum(b) / len(b) < sum(a) / len(a) else 'more'


def word(sides):
    """The words of the design, from what each judge that counts on both trees says."""
    if len(sides) < 2: return 'no word: fewer than two judges count on both trees'
    if set(sides) == {'none'}: return 'no difference shown (it does not mean «the same»)'
    if len(set(sides)) == 1: return 'a review of 2.0.6 finds %s defects' % sides[0]
    return 'it depends on who judges'


def main():
    readings, cases, claims = table('readings.tsv'), table('new_cases.tsv'), {c['claim']: c for c in table('claims.tsv')}
    votes, first = table('new_votes.tsv'), {o['defect']: o for o in table('outcomes.tsv')}
    tree = {r['reading']: r['tree'] for r in readings}
    for c in cases:
        assert c['claim'] in claims and c['exit_' + SIDE[tree[c['reading']]].replace('.', '_')] == '1', c
    for c in claims.values(): assert (c['where'] == 'list') == (c['claim'] in first), c
    assert len({(v['tree'], v['judge'], v['session'], v['claim'], v['kind']) for v in votes}) == len(votes)
    yes = Counter((v['judge'], v['tree'], v['kind'], v['claim']) for v in votes if v['vote'] == 'yes')
    bad = Counter((v['judge'], v['tree'], v['kind'], v['claim']) for v in votes if v['vote'] == 'yes' and v['word'] in ('silent', 'lost'))
    found = {r['reading']: {c['claim'] for c in cases if c['reading'] == r['reading']} for r in readings}
    on = {t: set().union(*(found[r] for r in found if tree[r] == t)) for t in 'ab'}

    print('1. the reviews (%d) and their cases (%d, %d rows)' % (len(readings), len({(c['reading'], c['file']) for c in cases}), len(cases)))
    for t in 'ab':
        rs = [r for r in readings if r['tree'] == t]
        print('  %s: %d reviews, %s; claims %d, of them outside the list of the 50: %d; reviews that left nothing: %d' % (
            SIDE[t], len(rs), dict(sorted(Counter(r['end'] for r in rs).items())), len(on[t]), sum(claims[c]['where'] == 'outside' for c in on[t]), sum(not found[r['reading']] for r in rs)))
    split = {r['pair'] for r in readings if r['split'] == 'yes'}
    print('  pairs split by a stop of ours: %d %s' % (len(split), sorted(split, key=int) or ''))

    print('2. the judges')
    counts, ok, serious = {}, {}, {}
    for j in (KIMI, GEMINI):
        for t in 'ab':
            false = sorted({v['claim'] for v in votes if v['kind'] == 'false' and v['tree'] == t})
            taken = [c for c in false if yes[j, t, 'false', c] >= 2]
            counts[j, t] = len(taken) < 2
            ok[j, t] = {c for c in on[t] if yes[j, t, 'found', c] >= 2}
            serious[j, t] = {c for c in ok[j, t] if bad[j, t, 'found', c] >= 2}
            asked = {v['claim'] for v in votes if v['kind'] == 'found' and v['tree'] == t and v['judge'] == j}
            assert asked == on[t], (j, t, asked ^ on[t])
            print('  %s on %s: accepts %d of %d, serious %d; of the %d false claims it accepts %d%s' % (
                j, SIDE[t], len(ok[j, t]), len(on[t]), len(serious[j, t]), len(false), len(taken), '' if counts[j, t] else ': IT DOES NOT COUNT HERE'))
    judges = [j for j in (KIMI, GEMINI) if counts[j, 'a'] and counts[j, 'b']]
    enough = all(sum(r['tree'] == t for r in readings) >= 10 for t in 'ab')

    def numbers(j, t, sets, but=(), drop=()):
        return [len((found[r['reading']] & sets[j, t]) - set(but)) for r in readings if r['tree'] == t and r['pair'] not in drop]

    print('3. the main number: accepted defects of 2.0.6 outside the list of the 50')
    exits = {c: {x['exit_2_0_4'] for x in cases if x['claim'] == c} for c in on['b']}   # the cases of both sides
    age = {c: 'already in 2.0.4' if '1' in e else 'not seen in 2.0.4' if '0' in e else 'it cannot be said' for c, e in exits.items()}
    for j in (KIMI, GEMINI):
        new = {c for c in ok[j, 'b'] if claims[c]['where'] == 'outside'}
        per = numbers(j, 'b', {(j, 'b'): new})
        print('  %s%s: %d in all, %.2f for each review; serious %d' % (j, '' if counts[j, 'b'] else ' (IT DOES NOT COUNT HERE)', len(new), sum(per) / len(per) if per else 0, len(new & serious[j, 'b'])))
        for a in ('already in 2.0.4', 'not seen in 2.0.4', 'it cannot be said'):
            these = {c for c in new if age[c] == a}
            print('      %s: %d, serious %d%s' % (a, len(these), len(these & serious[j, 'b']), ': ' + ', '.join(sorted(these)) if these else ''))
        old = {c for c in ok[j, 'a'] if claims[c]['where'] == 'outside'}
        print('      beside it, outside the list in the reviews of 2.0.4: %d, serious %d' % (len(old), len(old & serious[j, 'a'])))

    print('4. the rule, on all the accepted defects of a review')
    documented = {d for d, o in first.items() if o['outcome_2_0_6'] == 'documented'}
    for name, sets, but, drop in (('the rule', ok, (), ()), ('beside it: without the %d documented only' % len(documented), ok, documented, ()),
                                  ('beside it: serious ones', serious, (), ()), ('beside it: without the split pairs', ok, (), split)):
        if drop == split and not split: continue
        said = []
        for j in (KIMI, GEMINI):
            a, b = numbers(j, 'a', sets, but, drop), numbers(j, 'b', sets, but, drop)
            if not a or not b: continue
            lo, hi = interval(a, b)
            print('  %s, %s: 2.0.4 %.2f, 2.0.6 %.2f a review; difference %+.2f, from %+.2f to %+.2f, p=%.4f: %s' % (name, j, sum(a) / len(a), sum(b) / len(b), sum(b) / len(b) - sum(a) / len(a), lo, hi, share(a, b), side(a, b)))
            if j in judges: said.append(side(a, b))
        if name == 'the rule':
            print('  THE WORDS: %s' % (word(said) if enough else 'no word: fewer than ten reviews on a side'))

    print('5. the 50 of part 6, found again on 2.0.6')
    for o in ('left', 'documented', 'in_part', 'corrected'):
        group = {d for d, x in first.items() if x['outcome_2_0_6'] == o and x['accepted_by'] != 'none'}
        print('  %s: %d of %d%s' % (o, len(group & on['b']), len(group), ': ' + ', '.join(sorted(group & on['b'])) if group & on['b'] else ''))
    refused = {d for d, x in first.items() if x['accepted_by'] == 'none'}
    print('  refused by both judges then: %d of %d%s' % (len(refused & on['b']), len(refused), ': ' + ', '.join(sorted(refused & on['b'])) if refused & on['b'] else ''))
    print('  and on 2.0.4, all together: %d of %d' % (len(set(first) & on['a']), len(first)))

    print('6. what we knew already, on our private list')
    for t in 'ab':
        for j in (KIMI, GEMINI):
            for where in ('outside', 'list'):
                these = {c for c in ok[j, t] if claims[c]['where'] == where}
                print('  %s, %s, %s: %d accepted, known to us %d, new to us %d' % (SIDE[t], j, where, len(these), sum(claims[c]['known'] == 'yes' for c in these), sum(claims[c]['known'] != 'yes' for c in these)))

    print('7. the small check: six claims with the same scripts, the README before and after')
    for d in sorted({v['claim'] for v in votes if v['kind'] == 'promise'}):
        print('  %s: %s' % (d, '; '.join('%s yes %d of 3 on 2.0.4, %d of 3 on 2.0.6' % (j, yes[j, 'a', 'promise', d], yes[j, 'b', 'promise', d]) for j in (KIMI, GEMINI))))


if __name__ == '__main__':
    main()
