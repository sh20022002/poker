"""Texas Hold'em hand evaluator and Monte Carlo win probability (no pygame)."""

import random
from collections import Counter

RANKS_EVAL = ['2','3','4','5','6','7','8','9','T','J','Q','K','A']
RANK_TO_VAL = {r:i for i,r in enumerate(RANKS_EVAL, start=2)}

def _pack(values):
    """Pack up to five card values (2..14) into one number below 1e8.

    Base 15 keeps every kicker combination inside its category band.
    (Base 100 overflowed it: five kickers reached 1.4e9, so a high card
    could outscore a straight flush.)
    """
    sc = 0
    for v in values:
        sc = sc * 15 + v
    return sc


def best_7card_rank(cards7):
    # (Same simplified ranking logic as before)
    values = sorted([RANK_TO_VAL[c[0]] for c in cards7], reverse=True)
    suits = [c[1] for c in cards7]
    vcount = Counter(values)
    scount = Counter(suits)
    flush_suit = None
    for s in scount:
        if scount[s]>=5:
            flush_suit=s
            break
    flush_cards = []
    if flush_suit:
        # Take ranks from the cards themselves: `values` is sorted, so zipping it
        # with `suits` paired ranks with the wrong suits.
        flush_cards = sorted([RANK_TO_VAL[c[0]] for c in cards7 if c[1]==flush_suit], reverse=True)

    def top_straight(vals):
        uniq = sorted(set(vals), reverse=True)
        if 14 in uniq:
            uniq.append(1)
        run=1
        best=-1
        for i in range(len(uniq)-1):
            if uniq[i]-1==uniq[i+1]:
                run+=1
                if run>=5:
                    best = max(best, uniq[i-run+2])
            else:
                run=1
        return best

    straight_top= top_straight(values)
    flush_str_top= -1
    if len(flush_cards)>=5:
        flush_str_top= top_straight(flush_cards)

    # Category approach
    counts = sorted(vcount.values(), reverse=True)
    v_by_desc = sorted(vcount, key=lambda v: (vcount[v],v), reverse=True)

    if flush_str_top>0:
        return 9_00000000 + flush_str_top
    if counts[0]==4:  # quads
        fourv= v_by_desc[0]
        kicker= v_by_desc[1]
        return 8_00000000 + fourv*100 + kicker
    if counts[0]==3 and counts[1]>=2:  # full house (also two trips in 7 cards)
        tv= v_by_desc[0]
        pv= v_by_desc[1]
        return 7_00000000 + tv*100 + pv
    if flush_suit:
        return 6_00000000 + _pack(flush_cards[:5])
    if straight_top>0:
        return 5_00000000 + straight_top
    if counts[0]==3:
        threev= v_by_desc[0]
        k1= v_by_desc[1]
        k2= v_by_desc[2]
        return 4_00000000 + threev*10000 + k1*100 + k2
    if counts[0]==2 and counts[1]==2:
        p1= v_by_desc[0]
        p2= v_by_desc[1]
        k= v_by_desc[2]
        if p1<p2: p1,p2=p2,p1
        return 3_00000000 + p1*10000 + p2*100 + k
    if counts[0]==2:
        pv= v_by_desc[0]
        ks= v_by_desc[1:4]
        sc= pv*1000000
        mul=10000
        for x in ks:
            sc+= x*mul
            mul//=100
        return 2_00000000+sc
    # high card
    return 1_00000000 + _pack(v_by_desc[:5])

def hero_win_probability(hero2, known_comm, opponents, sims=2000):
    deck= [r+s for r in RANKS_EVAL for s in 'cdhs']
    used= set(hero2+ known_comm)
    deck= [c for c in deck if c not in used]
    need= 5- len(known_comm)
    if need<0: need=0
    if need> len(deck):
        return 0.0
    wins=0
    ties=0
    for _ in range(sims):
        if need>0:
            draw= random.sample(deck, need)
            board= known_comm+ draw
        else:
            board= known_comm
        leftover= [x for x in deck if x not in board]
        hero7= hero2+ board
        hero_sc= best_7card_rank(hero7)
        best_opp= -1
        eq_opp=0
        use_deck= leftover[:]
        if len(use_deck)< opponents*2:
            continue
        for o in range(opponents):
            oc= random.sample(use_deck,2)
            for y in oc: use_deck.remove(y)
            sc= best_7card_rank(oc+ board)
            if sc> best_opp:
                best_opp= sc
                eq_opp=1
            elif sc== best_opp:
                eq_opp+=1
        if hero_sc> best_opp:
            wins+=1
        elif hero_sc== best_opp:
            ties+=1
    total= sims
    if total==0: return 0.0
    return (wins+0.5* ties)/ total
