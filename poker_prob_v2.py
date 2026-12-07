import pygame
import os
import sys
import random
from collections import Counter
from itertools import combinations

################################################################################
# 1. Configuration & Window Setup
################################################################################

# Desired startup window size
WIN_WIDTH = 1200
WIN_HEIGHT = 800


# Initialize Pygame with that window size
pygame.init()
screen = pygame.display.set_mode((WIN_WIDTH, WIN_HEIGHT))
pygame.display.set_caption("Texas Hold'em (Scaled UI & Background)")

# Load & scale your background image to fill the window
# Provide the actual path to your background PNG below
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
background_path = os.path.join(BASE_DIR, "background.png")
try:
    bg_image = pygame.image.load(background_path)
    bg_image = pygame.transform.scale(bg_image, (WIN_WIDTH, WIN_HEIGHT))
except:
    bg_image = None
    print("Could not load background. Will use a plain color instead.")

# We define a “scale factor” for layout. All coordinates will be relative
# to a baseline 1200x800 design. If you change WIN_WIDTH/HEIGHT, everything scales.
SCALE_X = WIN_WIDTH / 1200.0
SCALE_Y = WIN_HEIGHT / 800.0

GAP = int(10 * SCALE_X)

# We’ll set up some fonts (scaled if you want them bigger/smaller).
base_font_size = 24
font_size = int(base_font_size * (SCALE_X + SCALE_Y)/2)  # average scale
font_20 = pygame.font.SysFont(None, font_size)
font_30 = pygame.font.SysFont(None, int(font_size * 1.5))

# The number of players (2..10)
num_players = 2

################################################################################
# 2. Minimal 7-card evaluator and probability (same as before)
################################################################################

from poker_eval import RANKS_EVAL, RANK_TO_VAL, best_7card_rank, hero_win_probability

################################################################################
# 3. Load a background & define geometry for placeholders / deck region
################################################################################

# We'll define a “deck area” that starts lower. We'll define placeholders near top.
# We scale all distances by our scale factors.

# Base geometry for hero placeholders
BASE_HERO_POS = [(50,30), (140,30)]  # x,y pairs in 1200x800 coordinates
BASE_COMM_POS = [(300,30),(390,30),(480,30),(570,30),(660,30)]

# We'll define “plusRect” etc in base coords, then scale
BASE_PLUS_RECT = (210, 5, 30, 30)   # x,y,w,h
BASE_MINUS_RECT= (250, 5, 30, 30)
BASE_RESET_RECT= (290, 5, 70, 30)

# Card deck base offset
# We will place suits in rows, ranks in columns, starting at y=200 in the base design
CARD_START_Y= 200

def scaled_rect(x,y,w,h):
    return pygame.Rect(int(x*SCALE_X), int(y*SCALE_Y), int(w*SCALE_X), int(h*SCALE_Y))

def scale_coord(x,y):
    return (int(x*SCALE_X), int(y*SCALE_Y))

# We'll store hero_coords, comm_coords in actual screen coords:
hero_coords= [scale_coord(*p) for p in BASE_HERO_POS]
comm_coords= [scale_coord(*p) for p in BASE_COMM_POS]
plusRect= scaled_rect(*BASE_PLUS_RECT)
minusRect= scaled_rect(*BASE_MINUS_RECT)
resetRect= scaled_rect(*BASE_RESET_RECT)

# We'll define cardWidth/cardHeight after scaling
CARD_WIDTH = int(72 * SCALE_X)
CARD_HEIGHT= int(100 * SCALE_Y)

################################################################################
# 4. Load & Sort the actual card images
################################################################################

SUIT_ORDER = ["clubs","diamonds","hearts","spades"]
RANK_ORDER = ["2","3","4","5","6","7","8","9","10","jack","queen","king","ace"]

def parse_filename(fn):
    base= fn.lower().replace('.png','').replace('.svg','')
    parts= base.split('_')
    if len(parts)<5:
        return ("unknown","unknown")
    # e.g. "english","pattern","10","of","diamonds"
    rank= parts[2]
    suit= parts[4]
    return (suit, rank)

cards_folder= os.path.join(BASE_DIR, "cards")
all_files= [f for f in os.listdir(cards_folder) if f.lower().endswith(('.png','.svg'))]

card_entries=[]
for fn in all_files:
    path= os.path.join(cards_folder, fn)
    try:
        surf= pygame.image.load(path)
    except:
        print("Could not load", fn)
        continue
    suit,rank= parse_filename(fn)
    if suit not in SUIT_ORDER or rank not in RANK_ORDER:
        continue  # not one of the 52 cards (e.g. a duplicate download)
    card_entries.append((fn, surf, suit, rank))

def card_sort_key(e):
    fn,surf,su,ra=e
    try: si= SUIT_ORDER.index(su)
    except: si=99
    try: ri= RANK_ORDER.index(ra)
    except: ri=99
    return (si,ri)

card_entries.sort(key=card_sort_key)


# Build a list of dict with scaled positions
sorted_cards=[]
for i,(fn,surf,su,ra) in enumerate(card_entries):
    si= SUIT_ORDER.index(su) if su in SUIT_ORDER else 99
    ri= RANK_ORDER.index(ra) if ra in RANK_ORDER else 99
    x= ri*(CARD_WIDTH+GAP)+ GAP
    y= si*(CARD_HEIGHT+ GAP)+ GAP + int(CARD_START_Y*SCALE_Y)
    sorted_cards.append({
        "filename":fn,
        "surface": surf,
        "suit": su,
        "rank": ra,
        "x": x,
        "y": y,
        "picked": False
    })

################################################################################
# 5. Data structures for placeholders
################################################################################
hero_place= [None,None]
comm_place= [None]*5

def card_eval_str(index):
    """Convert sorted_cards[index] => e.g. 'Ah','Td' for evaluation."""
    c= sorted_cards[index]
    su= c["suit"]
    ra= c["rank"]
    SUIT_MAP= {"clubs":"c","diamonds":"d","hearts":"h","spades":"s"}
    RANK_MAP= {"2":"2","3":"3","4":"4","5":"5","6":"6","7":"7","8":"8","9":"9",
               "10":"T","jack":"J","queen":"Q","king":"K","ace":"A"}
    if su not in SUIT_MAP or ra not in RANK_MAP:
        return "??"
    return RANK_MAP[ra]+ SUIT_MAP[su]

def get_hero_eval():
    out=[]
    for pl in hero_place:
        if pl is not None:
            out.append(card_eval_str(pl))
    return out

def get_comm_eval():
    out=[]
    for pl in comm_place:
        if pl is not None:
            out.append(card_eval_str(pl))
    return out

def current_probability():
    # need 2 hero
    hero2= get_hero_eval()
    if len(hero2)<2:
        return 0.0
    comm= get_comm_eval()
    opp= max(num_players-1,0)
    return hero_win_probability(hero2, comm, opp, 2000)

def reset_all():
    global hero_place, comm_place
    for c in sorted_cards:
        c["picked"]=False
    hero_place=[None,None]
    comm_place=[None]*5

prob=0.0

################################################################################
# 6. Main Loop
################################################################################
running=True
clock= pygame.time.Clock()

while running:
    clock.tick(30)
    for event in pygame.event.get():
        if event.type==pygame.QUIT:
            running=False
        elif event.type==pygame.MOUSEBUTTONDOWN:
            mx,my= event.pos  # where this click happened
            # plus?
            if plusRect.collidepoint(mx,my):
                if num_players<10:
                    num_players+=1
                    prob= current_probability()
            elif minusRect.collidepoint(mx,my):
                if num_players>2:
                    num_players-=1
                    prob= current_probability()
            elif resetRect.collidepoint(mx,my):
                reset_all()
                prob=0.0
            else:
                # placeholders: hero
                for i,(sx,sy) in enumerate(hero_coords):
                    r= pygame.Rect(sx,sy, CARD_WIDTH, CARD_HEIGHT)
                    if r.collidepoint(mx,my):
                        # if there's a card, unpick
                        if hero_place[i] is not None:
                            idx= hero_place[i]
                            sorted_cards[idx]["picked"]=False
                            hero_place[i]=None
                            prob= current_probability()
                        break
                else:
                    # placeholders: community
                    for i,(sx,sy) in enumerate(comm_coords):
                        r= pygame.Rect(sx,sy, CARD_WIDTH, CARD_HEIGHT)
                        if r.collidepoint(mx,my):
                            if comm_place[i] is not None:
                                idx= comm_place[i]
                                sorted_cards[idx]["picked"]=False
                                comm_place[i]=None
                                prob= current_probability()
                            break
                    else:
                        # deck
                        needed_hero= hero_place.count(None)
                        needed_comm= comm_place.count(None)
                        if needed_hero>0 or needed_comm>0:
                            for i,c in enumerate(sorted_cards):
                                if c["picked"]:
                                    continue
                                rx,ry= c["x"], c["y"]
                                rr= pygame.Rect(rx, ry, CARD_WIDTH,CARD_HEIGHT)
                                if rr.collidepoint(mx,my):
                                    # pick
                                    c["picked"]= True
                                    placed=False
                                    # hero first
                                    for hh in range(2):
                                        if hero_place[hh] is None:
                                            hero_place[hh]= i
                                            placed=True
                                            break
                                    if not placed:
                                        for cc in range(5):
                                            if comm_place[cc] is None:
                                                comm_place[cc]= i
                                                break
                                    prob= current_probability()
                                    break

    # draw background or fill color
    if bg_image:
        screen.blit(bg_image,(0,0))
    else:
        screen.fill((0,120,0))

    # draw plus/minus/reset
    pygame.draw.rect(screen,(0,200,0), plusRect)
    txtp= font_20.render("+",True,(0,0,0))
    screen.blit(txtp, (plusRect.x+ plusRect.w//3, plusRect.y))

    pygame.draw.rect(screen,(200,0,0), minusRect)
    txtm= font_20.render("-",True,(0,0,0))
    screen.blit(txtm, (minusRect.x+ minusRect.w//3, minusRect.y))

    pygame.draw.rect(screen,(80,80,80), resetRect)
    txtr= font_20.render("Reset", True, (255,255,255))
    screen.blit(txtr, (resetRect.x+5, resetRect.y+5))

    # label
    txtn= font_20.render(f"Players: {num_players}", True, (255,255,255))
    screen.blit(txtn, (int(100*SCALE_X), int(10*SCALE_Y)))

    # draw placeholders hero
    for i,(sx,sy) in enumerate(hero_coords):
        pygame.draw.rect(screen, (255,255,255), (sx,sy,CARD_WIDTH,CARD_HEIGHT),2)
        idx= hero_place[i]
        if idx is not None:
            card_surf= sorted_cards[idx]["surface"]
            scaled= pygame.transform.scale(card_surf,(CARD_WIDTH,CARD_HEIGHT))
            screen.blit(scaled,(sx,sy))

    # placeholders community
    for i,(sx,sy) in enumerate(comm_coords):
        pygame.draw.rect(screen, (255,255,0), (sx,sy,CARD_WIDTH,CARD_HEIGHT),2)
        idx= comm_place[i]
        if idx is not None:
            card_surf= sorted_cards[idx]["surface"]
            scaled= pygame.transform.scale(card_surf,(CARD_WIDTH,CARD_HEIGHT))
            screen.blit(scaled,(sx,sy))

    # deck
    for i,c in enumerate(sorted_cards):
        if not c["picked"]:
            surf= c["surface"]
            sc= pygame.transform.scale(surf,(CARD_WIDTH,CARD_HEIGHT))
            screen.blit(sc, (c["x"], c["y"]))

    # Probability
    ptxt= font_30.render(f"Win%: {prob*100:.1f}%", True, (255,255,255))
    screen.blit(ptxt, (int(800*SCALE_X), int(10*SCALE_Y)))

    pygame.display.flip()

pygame.quit()
sys.exit(0)
