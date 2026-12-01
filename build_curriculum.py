#!/usr/bin/env python3
"""
Build the Kani-WK anti-kanji-blindness Japanese curriculum:
- Covers all 2,136 Joyo kanji + top high-frequency immersion non-Joyo kanji (~2,228 total)
- Ordered frequency-first (Jiten rank) with component prerequisite ordering
  and hard visual-twin anti-interference spacing
- Pairs each kanji with 2-4 high-frequency modern kanji-locked (i+1) vocabulary words
  drawn from Manabi 2.7k + JMdict + JPDB v2.2 frequency
- Computes component breakdowns, radical English names, and explicit twin-vs-twin
  component diffs to combat kanji blindness.
"""

import csv
import gzip
import heapq
import html
import json
import re
import sqlite3
import tarfile
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from jiten import load_jiten_vocab_freq

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUT_DIR = BASE_DIR / "build"
OUT_DIR.mkdir(parents=True, exist_ok=True)

KANJI_DB_PATH = Path(
    "/home/bee/kanji_anki_sonarqube_work3/app/src/main/assets/dictionaries/kanji_dictionary.db"
)
SIMILAR_TSV_PATH = Path(
    "/home/bee/kanji_anki_sonarqube_work3/app/src/main/res/raw/similar_kanji.tsv"
)
KIKU_DB_TAR_PATH = Path(
    "/home/bee/.local/share/Anki2/User 1/collection.media/_kiku_db_main.tar"
)
JMDICT_GZ_PATH = DATA_DIR / "JMdict_e.gz"
MANABI_CSV_PATH = DATA_DIR / "manabi.csv"
JPDB_ZIP_PATH = DATA_DIR / "jpdb_freq.zip"

KANJI_RE = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf]")
KANA_RE = re.compile(r"^[\u3040-\u309f\u30a0-\u30ffー]+$")

# Every word JPDB ranks this high gets a card, however many words its kanji already have
COMMON_RANK = 3000
# A word neither JPDB nor Jiten ranks this high can lose its card
RARE_RANK = 50000
# Place names, which are what 媛 and 栃 are mostly used for
KEPT_WORDS = {"愛媛", "栃木県"}

NUM_LEVELS = 60
# Kanji in a wave. Its words come after them
WAVE_SIZE = 4

# Readings JPDB and Jiten can't settle, or get wrong: both rank 妃 as ひ, as in 王妃, but alone it's きさき
READING_FIXES = {"菌": "きん", "擦りつける": "こすりつける", "剝ぐ": "はぐ", "阿": "あ", "妃": "きさき", "戦": "いくさ"}

# Human-friendly English names for radical variants and non-keyword components
RADICAL_NAMES = {
    "亻": "person",
    "扌": "hand",
    "氵": "water",
    "彳": "step",
    "忄": "heart",
    "犭": "beast",
    "⺨": "beast",
    "礻": "spirit",
    "衤": "clothes",
    "刂": "knife",
    "灬": "fire",
    "艹": "grass",
    "⺾": "grass",
    "⻌": "road",
    "辶": "road",
    "⻖": "mound (left)",
    "⻏": "village (right)",
    "阝": "mound/village",
    "宀": "roof",
    "广": "shelter",
    "疒": "sickness",
    "⺮": "bamboo",
    "⺤": "claw",
    "爫": "claw",
    "⺍": "three sparks",
    "⺦": "split wood",
    "⻞": "eat",
    "飠": "eat",
    "糹": "thread",
    "釒": "metal",
    "訁": "words",
    "覀": "cover/west",
    "耂": "old",
    "⺹": "old",
    "匸": "hiding box",
    "匚": "box",
    "凵": "open box",
    "冂": "border",
    "冖": "crown",
    "冫": "ice",
    "勹": "wrap",
    "卩": "seal",
    "厂": "cliff",
    "厶": "private",
    "廴": "long stride",
    "廾": "two hands",
    "弋": "arrow",
    "彐": "snout",
    "彑": "snout",
    "彡": "bristles",
    "戈": "halberd",
    "攴": "strike",
    "攵": "strike",
    "夂": "go slowly",
    "夊": "go slowly",
    "尢": "lame",
    "尸": "flag/body",
    "屮": "sprout",
    "巛": "river",
    "幺": "tiny",
    "虍": "tiger",
    "隹": "short-tail bird",
    "隶": "capture",
    "韋": "tanned leather",
    "頁": "head/page",
    "髟": "long hair",
    "鬥": "fight",
    "鬯": "herb wine",
    "鬲": "cauldron",
    "鹵": "salt",
    "黽": "frog",
    "鼎": "tripod",
    "齊": "alike",
    "𠂉": "gun/recline",
    "𡗗": "spring-top",
    "𢦏": "lance-cut",
    "𠦝": "morning-sun",
    "𠂢": "branching water",
    "龶": "sprout-stem",
    "咅": "spit/part",
    "㑒": "all/assemble",
    "业": "bush/work",
    "戋": "small halberd",
    "啇": "stem/base",
    "冓": "frame",
    "㐮": "unbutton/yield",
    "开": "two hands/open",
    "尞": "bonfire",
    "关": "horns-big",
    "マ": "katakana ma",
    "丂": "obstruct",
    "賁": "ornate",
    "夋": "dawdle",
    "兹": "here/double-thread",
    "侖": "order/think",
    "并": "combine",
    "喿": "chirp",
    "䍃": "pottery/vase",
    "翟": "pheasant",
    "氐": "bottom/clan",
    "蒦": "measure/bird-hand",
    "夹": "pinch",
    "㕣": "marsh",
    "劦": "triple power",
    "卬": "look up",
    "冋": "wilderness",
    "夗": "turn over",
    "朿": "thorn",
    "尓": "thus",
    "丰": "lush",
    "奐": "brilliant",
    "尃": "spread",
    "乇": "entrust",
    "菐": "dense thicket",
    "埶": "plant/skill",
    "冘": "hesitate",
    "㓁": "net",
    "荅": "bean/answer",
    "丩": "twist",
    "奞": "spread wings",
    "壴": "drum stand",
    "睘": "gaze wide",
    "夆": "butt/meet",
    "丨": "line",
    "丶": "drop",
    "丿": "slide",
    "乙": "second/hook",
    "亅": "barb",
    "亠": "lid",
    "儿": "legs",
    "八": "eight/fins",
    "几": "table",
    "匕": "spoon",
    "卜": "toe/oracle",
    "又": "again/hand",
    "囗": "enclosure",
    "夕": "evening",
    "寸": "inch/measure",
    "小": "small",
    "己": "self",
    "巾": "towel/cloth",
    "干": "dry",
    "弓": "bow",
    "斤": "axe",
    "歹": "death/bare bone",
    "殳": "weapon",
    "毋": "do not",
    "氏": "clan",
    "爪": "claw",
    "爿": "split wood",
    "片": "slice",
    "牙": "fang",
    "玄": "mysterious",
    "瓦": "tile",
    "甘": "sweet",
    "疋": "bolt of cloth",
    "癶": "dotted tent",
    "皿": "dish",
    "矛": "spear",
    "矢": "arrow",
    "示": "altar/show",
    "禸": "track",
    "禾": "grain",
    "穴": "hole",
    "网": "net",
    "罒": "eye-net",
    "羊": "sheep",
    "羽": "feather",
    "而": "beard/and",
    "耒": "plow",
    "聿": "brush",
    "臣": "retainer",
    "至": "arrive",
    "臼": "mortar",
    "舌": "tongue",
    "舛": "oppose",
    "舟": "boat",
    "艮": "stopping/root",
    "襾": "cover",
    "角": "horn/angle",
    "谷": "valley",
    "豆": "bean",
    "豕": "pig",
    "豸": "badger",
    "貝": "shell/money",
    "辛": "spicy",
    "辰": "dragon/morning",
    "邑": "city",
    "酉": "sake jar",
    "釆": "distinguish",
    "里": "village",
    "阜": "mound",
    "非": "not/wrong",
    "革": "leather",
    "韭": "leek",
    "骨": "bone",
    "鬼": "demon",
    "鹿": "deer",
    "麥": "wheat",
    "麻": "hemp",
    "黍": "millet",
    "黹": "embroidery",
    "鼓": "drum",
    "鼠": "rat",
    "鼻": "nose",
    "歯": "tooth",
    "亀": "turtle",
    "侖": "order",
    "叚": "borrow",
    "僉": "all together",
    "喬": "tall",
    "専": "specialty",
    "兑": "exchange",
    "兌": "exchange",
    "夬": "part/decide",
    "扁": "flat",
    "莫": "endless/grass-sun",
    "曼": "extend",
    "亶": "sincere",
    "尌": "stand up",
    "睪": "spy out",
    "𠂇": "left-cross",
    "𠂊": "wrap-person",
    "⺁": "cliff",
    "⺄": "hook",
    "⺈": "knife-top",
    "⺋": "seal",
    "⺌": "triceratops/small",
    "⺗": "heart-bottom",
    "⺣": "fire-dots",
    "⺪": "cloth",
    "⺫": "net-eye",
    "⺬": "altar",
    "⺷": "sheep-top",
    "⺼": "flesh/moon",
    "⺽": "mortar",
    "⻀": "grass",
    "⻂": "clothes",
    "⻃": "west-cover",
    "⻉": "shell",
    "⻕": "valley",
    "⻗": "rain-top",
    "⻝": "eat",
    "⻤": "demon",
    "⻥": "fish",
    "⻦": "bird",
}

# Crisp visual-diff hints for famous atomic/minimal-stroke lookalike pairs
ATOMIC_DIFF_NOTES = {
    ("末", "未"): "末 has a LONGER top bar (tip/end); 未 has a SHORTER top bar (not yet grown)",
    ("土", "士"): "土 has a wider bottom bar (earth); 士 has a wider top bar (samurai shoulders)",
    ("人", "入"): "人 leans left-over-right (person); 入 leans right-over-left (enter)",
    ("右", "左"): "右 holds a mouth 口 (right); 左 holds craft 工 (left)",
    ("右", "石"): "右 strokes poke above top bar (right); 石 stays flat under cliff top (stone)",
    ("牛", "午"): "牛 has a horn poking through the top (cow); 午 is flat on top (noon)",
    ("大", "太"): "太 adds a dot underneath (fat/thick)",
    ("大", "犬"): "犬 adds a dot at top-right (dog's ear)",
    ("太", "犬"): "太 has dot at bottom (fat); 犬 has dot at top-right (dog)",
    ("日", "目"): "日 has 1 inner bar (sun/day); 目 has 2 inner bars (eye)",
    ("白", "自"): "白 has 1 inner bar (white); 自 has 2 inner bars (self/nose)",
    ("千", "干"): "千 has a slanted top stroke (thousand); 干 has a flat top bar (dry)",
    ("万", "方"): "方 adds a top lid dot (direction); 万 has a flat top (10,000)",
    ("王", "玉"): "玉 adds a gem dot inside (jewel)",
    ("王", "主"): "主 adds a drop on top (master/main)",
    ("玉", "主"): "玉 has dot inside (jewel); 主 has dot on top (master)",
    ("刀", "力"): "力 pokes straight through the top (power); 刀 stops at the top bar (sword)",
    ("天", "夫"): "夫 pokes through the top bar (husband); 天 stops under the top bar (heaven)",
    ("由", "甲"): "由 pokes UP (reason); 甲 pokes DOWN (armor/shell)",
    ("由", "申"): "由 pokes only UP (reason); 申 pokes BOTH up and down (say/report)",
    ("甲", "申"): "甲 pokes only DOWN (armor); 申 pokes BOTH up and down (say/report)",
    ("貝", "見"): "貝 has straight stubby legs (shell/money); 見 has bent walking legs 儿 (see)",
    ("官", "宮"): "宮 has two separate rooms (palace); 官 connects them along a spine (bureaucrat)",
    ("鳥", "烏"): "鳥 has an eye stroke inside (bird); 烏 is missing the eye — black crow!",
    ("己", "已"): "己 is open on the left (self); 已 is half-closed (already)",
    ("候", "侯"): "候 adds a vertical line inside (season/climate); 侯 has no vertical line (marquis)",
    ("微", "徴"): "微 has 几 legs at bottom (faint/tiny); 徴 has 王 king at bottom (sign/levy)",
    ("縁", "緑"): "縁 has 彑 snout on top-right (edge/fate); 緑 has water 氺 below (green)",
    ("帥", "師"): "師 has a flat top bar 一 on the right (teacher); 帥 has no top bar (commander)",
    ("待", "持"): "待 has 彳 step (wait); 持 has 扌 hand (hold/have)",
    ("待", "特"): "待 has 彳 step (wait); 特 has 牜 cow (special)",
    ("持", "特"): "持 has 扌 hand (hold); 特 has 牜 cow (special)",
    ("時", "持"): "時 has 日 sun/day (time); 持 has 扌 hand (hold)",
    ("時", "待"): "時 has 日 sun/day (time); 待 has 彳 step (wait)",
    ("晴", "清"): "晴 has 日 sun (clear sky); 清 has 氵 water (pure)",
    ("晴", "精"): "晴 has 日 sun (clear sky); 精 has 米 rice (spirit/refined)",
    ("情", "清"): "情 has 忄 heart (feeling); 清 has 氵 water (pure)",
    ("請", "情"): "請 has 言 words (request); 情 has 忄 heart (feeling)",
    ("妹", "姉"): "妹 has 未 not-yet (younger sister); 姉 has 市 market/cloth (older sister)",
    ("賃", "貸"): "賃 has 任 entrust on top (wage/rent); 貸 has 代 substitute on top (lend)",
    ("買", "売"): "買 has 罒 net + 貝 money (buy); 売 has 士 samurai + 儿 legs (sell)",
    ("読", "続"): "読 has 言 words (read); 続 has 糸 thread (continue)",
    ("冷", "治"): "冷 has 冫 ice (cold); 治 has 氵 water (heal/govern)",
    ("氷", "水"): "氷 adds an extra ice drop on the left (ice)",
    ("永", "氷"): "永 has a drop on top (eternity); 氷 has a drop on the left (ice)",
    ("休", "体"): "休 is person + tree 木 (rest); 体 is person + origin 本 (body)",
    ("木", "本"): "本 adds a root slash at the bottom (book/origin)",
    ("白", "百"): "百 adds a flat top bar 一 (hundred)",
    ("間", "問"): "間 has sun 日 in gate (interval); 問 has mouth 口 in gate (ask)",
    ("聞", "間"): "聞 has ear 耳 in gate (hear); 間 has sun 日 in gate (interval)",
    ("聞", "問"): "聞 has ear 耳 in gate (hear); 問 has mouth 口 in gate (ask)",
    ("開", "閉"): "開 has two-hands 开 in gate (open); 閉 has talent 才 in gate (close)",
    ("飲", "飯"): "飲 has yawn 欠 on right (drink); 飯 has anti 反 on right (meal/rice)",
    ("銀", "根"): "銀 has metal 金 (silver); 根 has tree 木 (root)",
    ("眼", "銀"): "眼 has eye 目 (eyeball); 銀 has metal 金 (silver)",
    ("限", "銀"): "限 has mound 阝 (limit); 銀 has metal 金 (silver)",
    ("運", "連"): "運 has 軍 army + road (carry/luck); 連 has 車 car + road (connect/take along)",
    ("転", "伝"): "転 has car 車 (revolve/roll); 伝 has person 亻 (transmit)",
    ("往", "住"): "往 has step 彳 (journey); 住 has person 亻 (live/dwell)",
    ("注", "住"): "注 has water 氵 (pour); 住 has person 亻 (live/dwell)",
    ("柱", "住"): "柱 has tree 木 (pillar); 住 has person 亻 (live/dwell)",
    ("駐", "住"): "駐 has horse 馬 (park/station); 住 has person 亻 (live/dwell)",
    ("決", "快"): "決 has water 氵 (decide); 快 has heart 忄 (pleasant)",
    ("軽", "経"): "軽 has car 車 (lightweight); 経 has thread 糸 (pass through/sutra)",
    ("談", "淡"): "談 has words 言 (talk); 淡 has water 氵 (faint/pale)",
    ("試", "誠"): "試 has style 式 (try); 誠 has become 成 (sincerity)",
    ("議", "儀"): "議 has words 言 (deliberate); 儀 has person 亻 (ceremony)",
    ("態", "熊"): "態 has heart 心 at bottom (attitude); 熊 has fire dots 灬 (bear)",
    ("専", "博"): "専 has no left ten 十 (specialty); 博 has ten 十 on left + dot (broad/PhD)",
    ("壁", "璧"): "壁 has earth 土 at bottom (wall); 璧 has jewel 玉 at bottom (jade/flawless)",
    ("暦", "歴"): "暦 has sun 日 inside (calendar); 歴 has stop 止 inside (history/curriculum)",
    ("幕", "墓"): "幕 has cloth 巾 at bottom (curtain); 墓 has earth 土 at bottom (grave)",
    ("暮", "募"): "暮 has sun 日 at bottom (live/dusk); 募 has power 力 at bottom (recruit)",
    ("慕", "墓"): "慕 has heart ⺗ at bottom (yearn); 墓 has earth 土 at bottom (grave)",
    ("怒", "努"): "怒 has heart 心 at bottom (angry); 努 has power 力 at bottom (toil/effort)",
    ("感", "惑"): "感 has heart under all 咸 (feel); 惑 has heart under 或 (beguile/perplex)",
    ("想", "相"): "想 adds heart 心 underneath (thought/concept)",
    ("忘", "忙"): "忘 has heart 心 at bottom (forget); 忙 has heart 忄 on left (busy)",
    ("忠", "患"): "忠 has single middle 中 (loyalty); 患 has double skewer 串 (afflicted)",
    ("設", "没"): "設 has words 言 (establish); 没 has water 氵 (sink/die)",
    ("役", "投"): "役 has step 彳 (duty/role); 投 has hand 扌 (throw)",
    ("殺", "穀"): "殺 has X-tree on left (kill); 穀 has grain 禾 at bottom-left (cereals)",
    ("段", "投"): "段 has stepped bars on left (step/grade); 投 has hand 扌 (throw)",
    ("般", "船"): "般 has weapon 殳 on right (sort/general); 船 has 几+口 on right (ship)",
    ("盤", "磐"): "盤 has dish 皿 at bottom (tray/board); 磐 has stone 石 at bottom (bedrock)",
    ("摘", "適"): "摘 has hand 扌 (pluck/pick); 適 has road ⻌ (suitable)",
    ("滴", "摘"): "滴 has water 氵 (drop); 摘 has hand 扌 (pluck)",
    ("敵", "適"): "敵 has strike 攵 on right (enemy); 適 has road ⻌ on left (suitable)",
    ("備", "催"): "備 has cliff+use 用 (prepare); 催 has mountain+bird 崔 (sponsor/urge)",
    ("健", "建"): "健 adds person 亻 on left (healthy); 建 has no person (build)",
    ("律", "建"): "律 has step 彳 (law/rhythm); 建 has long-stride 廴 (build)",
    ("像", "象"): "像 adds person 亻 (statue/image); 象 is elephant/phenomenon",
    ("億", "憶"): "億 has person 亻 (100 million); 憶 has heart 忄 (recollection)",
    ("倍", "陪"): "倍 has person 亻 (double); 陪 has mound 阝 (accompany)",
    ("賠", "倍"): "賠 has shell/money 貝 (compensate); 倍 has person 亻 (double)",
    ("培", "倍"): "培 has earth 土 (cultivate); 倍 has person 亻 (double)",
    ("部", "陪"): "部 has village 阝 on RIGHT (section); 陪 has mound 阝 on LEFT (accompany)",
    ("検", "険"): "検 has tree 木 (examine); 険 has mound 阝 (steep/danger)",
    ("験", "検"): "験 has horse 馬 (test/verify); 検 has tree 木 (examine)",
    ("剣", "険"): "剣 has knife 刂 on RIGHT (sword); 険 has mound 阝 on LEFT (steep)",
    ("輪", "論"): "輪 has car 車 (wheel); 論 has words 言 (theory/argue)",
    ("輸", "愉"): "輸 has car 車 (transport); 愉 has heart 忄 (pleasure)",
    ("諭", "論"): "諭 has 俞 on right (admonish); 論 has 侖 on right (theory)",
    ("編", "偏"): "編 has thread 糸 (compile/knit); 偏 has person 亻 (partial/lean)",
    ("遍", "編"): "遍 has road ⻌ (everywhere); 編 has thread 糸 (compile)",
    ("篇", "編"): "篇 has bamboo ⺮ on top (volume/chapter); 編 has thread 糸 on left (compile)",
    ("補", "捕"): "補 has clothes 衤 (supplement/patch); 捕 has hand 扌 (catch)",
    ("浦", "捕"): "浦 has water 氵 (bay); 捕 has hand 扌 (catch)",
    ("舗", "補"): "舗 has flat/shop 舍 on left (shop/pave); 補 has clothes 衤 (supplement)",
    ("描", "猫"): "描 has hand 扌 (draw/sketch); 猫 has beast 犭 (cat)",
    ("採", "菜"): "採 has hand 扌 (pick/adopt); 菜 has grass 艹 on top (vegetable)",
    ("彩", "採"): "彩 has bristles 彡 on right (coloring); 採 has hand 扌 on left (pick)",
    ("授", "援"): "授 has 受 receive (confer/teach); 援 has 爰 aid (assist)",
    ("接", "按"): "接 has stand+woman 妾 (touch/contact); 按 has safe 安 (press/massage)",
    ("提", "振"): "提 has 是 right/sun (propose/carry); 振 has 辰 dragon (shake/wave)",
    ("損", "捐"): "損 has 員 member (loss/damage)",
    ("操", "燥"): "操 has hand 扌 (operate/chastity); 燥 has fire 火 (parched/dry)",
    ("騒", "燥"): "騒 has horse 馬 (boisterous/noise); 燥 has fire 火 (dry)",
    ("繰", "操"): "繰 has thread 糸 (reel/spin); 操 has hand 扌 (operate)",
    ("藻", "燥"): "藻 has grass 艹 + water 氵 (seaweed); 燥 has fire 火 (dry)",
    ("換", "喚"): "換 has hand 扌 (interchange); 喚 has mouth 口 (yell/summon)",
    ("喚", "嘆"): "喚 has 奐 (yell); 嘆 has 莫-like 𦰩 (sigh)",
    ("嘆", "難"): "嘆 has mouth 口 (sigh); 難 has short-tail bird 隹 (difficult)",
    ("漢", "嘆"): "漢 has water 氵 (China/Han); 嘆 has mouth 口 (sigh)",
    ("勤", "勧"): "勤 has 力 power + 堇 (diligence); 勧 has 力 power + 雚/隹 bird (recommend)",
    ("歓", "観"): "歓 has yawn 欠 (delight); 観 has see 見 (view/observe)",
    ("権", "観"): "権 has tree 木 (authority/right); 観 has see 見 (view)",
    ("獲", "穫"): "獲 has beast 犭 (seize/hunt); 穫 has grain 禾 (harvest)",
    ("護", "獲"): "護 has words 言 (safeguard); 獲 has beast 犭 (seize)",
    ("拡", "鉱"): "拡 has hand 扌 (broaden); 鉱 has metal 金 (mineral)",
    ("広", "拡"): "拡 adds hand 扌 (broaden/expand); 広 is wide",
    ("抗", "杭"): "抗 has hand 扌 (confront/resist); 杭 has tree 木 (stake/post)",
    ("航", "抗"): "航 has boat 舟 (navigate); 抗 has hand 扌 (confront)",
    ("坑", "抗"): "坑 has earth 土 (pit/mine); 抗 has hand 扌 (confront)",
    ("慌", "荒"): "慌 adds heart 忄 (disconcerted/panic); 荒 is laid waste/wild",
    ("慎", "鎮"): "慎 has heart 忄 (humility/careful); 鎮 has metal 金 (tranquilize/quell)",
    ("真", "直"): "真 has legs 八 at bottom (true); 直 has flat L-frame at bottom (straight)",
    ("値", "植"): "値 has person 亻 (value/price); 植 has tree 木 (plant)",
    ("置", "直"): "置 adds net 罒 on top (put/place); 直 is straight",
    ("殖", "植"): "殖 has death/bone 歹 (augment/breed); 植 has tree 木 (plant)",
    ("遺", "遣"): "遺 has 貴 precious (bequeath/leave behind); 遣 has 𠂤-box (dispatch)",
    ("違", "遠"): "違 has 韋 leather (differ); 遠 has 袁 robe (far)",
    ("達", "違"): "達 has 幸 happiness (accomplish); 違 has 韋 leather (differ)",
    ("週", "適"): "週 has 周 circumference (week); 適 has 啇 base (suitable)",
    ("遇", "過"): "遇 has 禺 monkey (interview/treat); 過 has 咼 bone (overdo/pass)",
    ("迫", "追"): "迫 has white 白 (urge/press); 追 has 𠂤 (chase)",
    ("返", "坂"): "返 has road ⻌ (return); 坂 has earth 土 (slope)",
    ("板", "坂"): "板 has tree 木 (board); 坂 has earth 土 (slope)",
    ("販", "版"): "販 has money 貝 (marketing/sell); 版 has slice 片 (printing block/edition)",
    ("仮", "坂"): "仮 has person 亻 (temporary); 坂 has earth 土 (slope)",
    ("鉄", "失"): "鉄 adds metal 金 on left (iron)",
    ("秩", "鉄"): "秩 has grain 禾 (order/regularity); 鉄 has metal 金 (iron)",
    ("迭", "送"): "迭 has 失 lose (transfer/alternate); 送 has 关 (send)",
    ("逃", "挑"): "逃 has road ⻌ (escape); 挑 has hand 扌 (challenge)",
    ("桃", "挑"): "桃 has tree 木 (peach); 挑 has hand 扌 (challenge)",
    ("跳", "挑"): "跳 has foot 足 (hop/leap); 挑 has hand 扌 (challenge)",
    ("眺", "跳"): "眺 has eye 目 (stare/gaze); 跳 has foot 足 (hop/leap)",
    ("兆", "逃"): "逃 adds road ⻌ (escape); 兆 is omen/trillion",
    ("訳", "駅"): "訳 has words 言 (translate/reason); 駅 has horse 馬 (station)",
    ("釈", "訳"): "釈 has distinguish 釆 (explanation/release); 訳 has words 言 (translate)",
    ("択", "訳"): "択 has hand 扌 (choose); 訳 has words 言 (translate)",
    ("沢", "訳"): "沢 has water 氵 (swamp/abundant); 沢 vs 択 (hand 扌 = choose)",
    ("謝", "射"): "謝 adds words 言 (apologize/thank); 射 is shoot",
    ("討", "訂"): "討 has inch 寸 (chastise/discuss); 訂 has nail 丁 (revise/correct)",
    ("訪", "防"): "訪 has words 言 (visit); 防 has mound 阝 (ward off/defend)",
    ("放", "防"): "放 has strike 攵 on right (release); 防 has mound 阝 on left (defend)",
    ("妨", "防"): "妨 has woman 女 (disturb/obstruct); 防 has mound 阝 (defend)",
    ("紡", "訪"): "紡 has thread 糸 (spinning); 訪 has words 言 (visit)",
    ("傍", "榜"): "傍 has person 亻 (bystander/side)",
    ("側", "測"): "側 has person 亻 (side); 測 has water 氵 (fathom/measure)",
    ("則", "測"): "測 adds water 氵 (measure); 則 is rule",
    ("賞", "償"): "償 adds person 亻 (reparation/atone); 賞 is prize",
    ("党", "堂"): "党 has legs 儿 (party/faction); 堂 has earth 土 (hall)",
    ("常", "党"): "常 has cloth 巾 at bottom (usual); 党 has legs 儿 (party)",
    ("掌", "常"): "掌 has hand 手 at bottom (palm/manipulate); 常 has cloth 巾 (usual)",
    ("賞", "常"): "賞 has money 貝 at bottom (prize); 常 has cloth 巾 (usual)",
    ("帳", "張"): "帳 has cloth 巾 (notebook/curtain); 張 has bow 弓 (stretch)",
    ("脹", "張"): "脹 has flesh 月 (dilate/swell); 張 has bow 弓 (stretch)",
    ("浪", "娘"): "浪 has water 氵 (wandering/wave); 娘 has woman 女 (daughter)",
    ("朗", "浪"): "朗 has moon 月 on right (melodious/cheerful); 浪 has water 氵 on left (wave)",
    ("廊", "朗"): "廊 has shelter 广 + village 阝 (corridor); 朗 has moon 月 (cheerful)",
    ("狼", "浪"): "狼 has beast 犭 (wolf); 浪 has water 氵 (wave)",
    ("浅", "銭"): "浅 has water 氵 (shallow); 銭 has metal 金 (coin)",
    ("残", "浅"): "残 has death 歹 (remainder); 浅 has water 氵 (shallow)",
    ("践", "銭"): "践 has foot 足 (tread/practice); 銭 has metal 金 (coin)",
    ("桟", "残"): "桟 has tree 木 (scaffold/jetty); 残 has death 歹 (remainder)",
    ("線", "綿"): "線 has spring 泉 (line); 綿 has white+cloth 帛 (cotton)",
    ("練", "錬"): "練 has thread 糸 (practice); 錬 has metal 金 (temper/refine)",
    ("恋", "変"): "恋 has heart 心 at bottom (romance); 変 has strike 攵 (change)",
    ("湾", "恋"): "湾 has water 氵 + bow 弓 (gulf/bay); 恋 has heart 心 (romance)",
    ("蛮", "恋"): "蛮 has bug 虫 at bottom (barbarian); 恋 has heart 心 (romance)",
    ("赤", "亦"): "赤 is red; 恋/変 top is 亦-like",
    ("師", "帰"): "帰 has broom 彐 on right (return home); 師 has flat top 一 + cloth 巾 (teacher)",
    ("掃", "帰"): "掃 has hand 扌 (sweep); 帰 has vertical lines 刂-like (return)",
    ("婦", "帰"): "婦 has woman 女 (lady/wife); 帰 has return",
    ("浸", "侵"): "浸 has water 氵 (immersed/soak); 侵 has person 亻 (encroach/invade)",
    ("寝", "浸"): "寝 has roof 宀 (lie down/sleep); 浸 has water 氵 (soak)",
    ("怒", "奴"): "怒 adds heart 心 (angry); 奴 is guy/slave",
    ("秒", "抄"): "秒 has grain 禾 (second); 抄 has hand 扌 (extract/copy)",
    ("妙", "秒"): "妙 has woman 女 (exquisite/strange); 秒 has grain 禾 (second)",
    ("砂", "秒"): "砂 has stone 石 (sand); 秒 has grain 禾 (second)",
    ("少", "小"): "少 adds a diagonal slash (few/little); 小 is small",
    ("季", "秀"): "季 has child 子 at bottom (season); 秀 has 乃 at bottom (excel)",
    ("委", "季"): "委 has woman 女 at bottom (committee/entrust); 季 has child 子 (season)",
    ("科", "料"): "科 has grain 禾 (department/course); 料 has rice 米 (fee/materials)",
    ("称", "秒"): "称 has 尔 on right (appellation/praise); 秒 has 少 (second)",
    ("移", "多"): "移 adds grain 禾 on left (shift/move)",
    ("税", "説"): "税 has grain 禾 (tax); 説 has words 言 (explain/theory)",
    ("脱", "税"): "脱 has flesh 月 (undress/escape); 税 has grain 禾 (tax)",
    ("鋭", "税"): "鋭 has metal 金 (pointed/sharp); 鋭 vs 説 (words 言)",
    ("悦", "説"): "悦 has heart 忄 (ecstasy/joy); 説 has words 言 (explain)",
    ("閲", "説"): "閲 has gate 門 (review/inspect); 説 has words 言 (explain)",
    ("暖", "援"): "暖 has sun 日 (warmth); 援 has hand 扌 (aid)",
    ("緩", "暖"): "緩 has thread 糸 (slacken/loose); 暖 has sun 日 (warmth)",
    ("暗", "音"): "暗 adds sun 日 on left (dark); 音 is sound",
    ("晴", "暗"): "晴 has 青 blue (clear sky); 暗 has 音 sound (dark)",
    ("昭", "照"): "照 adds fire dots 灬 at bottom (illuminate); 昭 is shining",
    ("招", "紹"): "招 has hand 扌 (beckon/invite); 紹 has thread 糸 (introduce)",
    ("超", "越"): "超 has 召 beckon (transcend); 越 has 戉 halberd (cross over)",
    ("趣", "超"): "趣 has 取 take (gist/taste); 超 has 召 beckon (transcend)",
    ("起", "超"): "起 has 己 self (wake/rise); 超 has 召 beckon (transcend)",
    ("赴", "起"): "赴 has 卜 oracle (proceed to); 起 has 己 self (rise)",
    ("記", "紀"): "記 has words 言 (write down/record); 紀 has thread 糸 (era/chronicle)",
    ("配", "記"): "配 has sake jar 酉 (distribute); 記 has words 言 (record)",
    ("改", "放"): "改 has 己 self on left (reformation); 放 has 方 direction on left (release)",
    ("故", "放"): "故 has 古 old (reason/late); 放 has 方 direction (release)",
    ("救", "牧"): "救 has 求 request (salvation/rescue); 牧 has 牛 cow (breed/pasture)",
    ("敬", "警"): "警 adds words 言 at bottom (admonish/police); 敬 is awe/respect",
    ("驚", "警"): "驚 has horse 馬 at bottom (wonder/surprised); 警 has words 言 (police)",
    ("数", "教"): "数 has 米+女 (number); 教 has 耂+子 (teach)",
    ("政", "攻"): "政 has 正 correct (politics); 攻 has 工 craft (attack)",
    ("功", "攻"): "功 has power 力 (achievement); 攻 has strike 攵 (attack)",
    ("効", "郊"): "効 has power 力 (merit/effect); 郊 has village 阝 (outskirts)",
    ("校", "効"): "校 has tree 木 (school); 効 has power 力 (effect)",
    ("絞", "校"): "絞 has thread 糸 (strangle/wring); 校 has tree 木 (school)",
    ("較", "校"): "較 has car 車 (contrast/compare); 校 has tree 木 (school)",
    ("項", "頂"): "項 has craft 工 (paragraph/item); 頂 has nail 丁 (peak/receive)",
    ("領", "預"): "領 has 令 orders (jurisdiction); 預 has 予 beforehand (deposit)",
    ("額", "顔"): "額 has 客 guest (amount/forehead); 顔 has 彦 boy (face)",
    ("願", "顧"): "願 has 原 meadow (petition/wish); 顧 has 雇 employ (look back)",
    ("頼", "類"): "頼 has 束 bundle (trust/request); 類 has 米+大 (sort/kind)",
    ("順", "須"): "順 has river 川 (obey/order); 須 has bristles 彡 (ought/by all means)",
    ("頒", "領"): "頒 has 分 divide (distribute); 領 has 令 orders (jurisdiction)",
    ("頭", "題"): "頭 has 豆 bean (head); 題 has 是 right (topic/title)",
    ("提", "題"): "提 has hand 扌 (propose); 題 has head 頁 (topic)",
    ("頑", "願"): "頑 has 元 origin (stubborn); 願 has 原 meadow (wish)",
    ("境", "鏡"): "境 has earth 土 (boundary); 鏡 has metal 金 (mirror)",
    ("競", "境"): "競 is twin 兄 (compete); 境 is earth + 竟 (boundary)",
    ("億", "意"): "億 adds person 亻 (100 million); 意 is idea/mind",
    ("暗", "意"): "暗 has sun 日 on left (dark); 意 has heart 心 at bottom (idea)",
    ("識", "職"): "識 has words 言 (discriminating/know); 職 has ear 耳 (post/employment)",
    ("織", "職"): "織 has thread 糸 (weave); 職 has ear 耳 (employment)",
    ("蔵", "臓"): "臓 adds flesh 月 on left (entrails/organ); 蔵 is storehouse",
    ("減", "滅"): "減 has 咸 all (dwindle/decrease); 滅 has 火 fire under 戊 (destroy/extinguish)",
    ("域", "城"): "域 has 或 (region); 城 has 成 become (castle)",
    ("誠", "城"): "誠 has words 言 (sincerity); 城 has earth 土 (castle)",
    ("盛", "成"): "盛 adds dish 皿 at bottom (boom/prosper)",
    ("威", "成"): "威 has woman 女 inside (intimidate/majesty)",
    ("載", "裁"): "載 has car 車 (ride/load/publish); 裁 has clothes 衣 (tailor/judge)",
    ("栽", "載"): "栽 has tree 木 (plantation); 載 has car 車 (load)",
    ("歳", "裁"): "歳 has stop 止 on top (year/age); 裁 has clothes 衣 (judge)",
    ("織", "識"): "織 has thread 糸 (weave); 識 has words 言 (knowledge)",
}


def kata_to_hira(text: str) -> str:
    out = []
    for ch in text:
        code = ord(ch)
        if 0x30A1 <= code <= 0x30F6:
            out.append(chr(code - 0x60))
        else:
            out.append(ch)
    return "".join(out)


def is_kanji(ch: str) -> bool:
    code = ord(ch)
    return (0x4E00 <= code <= 0x9FFF) or (0x3400 <= code <= 0x4DBF)


def extract_word_kanji(expr: str) -> list[str]:
    """Extract distinct kanji in order of appearance, resolving 々 to preceding kanji."""
    seen = set()
    res = []
    prev = None
    for ch in expr:
        if is_kanji(ch):
            prev = ch
            if ch not in seen:
                seen.add(ch)
                res.append(ch)
        elif ch == "々" and prev:
            pass
    return res


def clean_meaning_str(m: str) -> str:
    s = html.unescape(m).strip()
    s = re.sub(r"\([^)]*\)", "", s).strip()
    s = s.replace("occurence", "occurrence").replace("Occurence", "Occurrence")
    s = re.sub(r"\s+", " ", s)
    return s


def normalize_manabi_expr(expr: str, primary_reading: str) -> str | None:
    """Clean Manabi learner annotations like 見事(な), 感心(する), 一時(的), 人[じん]."""
    # Skip bracket-disambiguated duplicate suffix forms like 人[じん], 時[じ], 初[はつ]
    if "[" in expr or "]" in expr:
        return None
    # Handle parenthetical grammar suffixes like (する), (な), (の), (に), (だ), (と), (を)
    s = re.sub(r"[\(（](?:する|な|の|に|だ|と|を|が|て|た)[\)）]", "", expr)
    # Handle optional prefix/suffix kanji/kana in parens like 一時(的) or (お)茶:
    # if the inner text is part of the reading (or kanji), remove just the parens;
    # otherwise strip the parenthetical altogether.
    def _paren_sub(m):
        inner = m.group(1)
        if not inner:
            return ""
        if any(is_kanji(c) for c in inner):
            return inner
        if kata_to_hira(inner) in primary_reading:
            return inner
        return ""
    s = re.sub(r"[\(（]([^)）]*)[\)）]", _paren_sub, s).strip()
    # Reject anything still containing ASCII, spaces, tildes, or punctuation
    if not s or re.search(r"[\[\]\(\)（）~～〜\sA-Za-z0-9・、。！？]", s):
        return None
    return s


def make_furigana(expr: str, reading: str) -> str:
    """Align kanji expression with hiragana reading into Kiku's `漢字[かんじ]` ruby format."""
    if not any(is_kanji(c) or c == "々" for c in expr):
        return expr
    # Split expr into alternating (is_kanji_chunk, text) segments
    # Treat 々 as part of kanji chunk
    segs = []
    cur_is_k = None
    buf = []
    for ch in expr:
        k = is_kanji(ch) or ch == "々"
        if cur_is_k is None:
            cur_is_k = k
            buf = [ch]
        elif k == cur_is_k:
            buf.append(ch)
        else:
            segs.append((cur_is_k, "".join(buf)))
            cur_is_k = k
            buf = [ch]
    if buf:
        segs.append((cur_is_k, "".join(buf)))

    if len(segs) == 1 and segs[0][0]:
        return f"{expr}[{reading}]"

    # Build regex matching literal kana chunks (converted to hira) with wildcards for kanji chunks
    rdg_hira = kata_to_hira(reading)
    pat_parts = ["^"]
    for is_k, txt in segs:
        if is_k:
            pat_parts.append("(.+?)")
        else:
            pat_parts.append("(" + re.escape(kata_to_hira(txt)) + ")")
    pat_parts.append("$")
    m = re.match("".join(pat_parts), rdg_hira)
    if not m:
        return f"{expr}[{reading}]"

    out = []
    for idx, (is_k, txt) in enumerate(segs, start=1):
        grp = m.group(idx)
        if is_k:
            if out and not out[-1].endswith(" "):
                out.append(" ")
            out.append(f"{txt}[{grp}]")
        else:
            out.append(txt)
    return "".join(out).strip()


def load_kanji_sources():
    conn = sqlite3.connect(f"file:{KANJI_DB_PATH}?mode=ro", uri=True)
    cur = conn.cursor()
    kd_all = {}
    for row in cur.execute(
        "SELECT literal, meanings, on_readings, kun_readings, stroke_count, grade, radical, kanjidic_frequency, jiten_rank FROM kanji"
    ):
        kd_all[row[0]] = {
            "literal": row[0],
            "meanings": [x for x in row[1].split("\x1f") if x] if row[1] else [],
            "on": [x for x in row[2].split("\x1f") if x] if row[2] else [],
            "kun": [x for x in row[3].split("\x1f") if x] if row[3] else [],
            "strokes": row[4],
            "grade": row[5],
            "radical": row[6],
            "kd_freq": row[7],
            "jiten_rank": row[8],
        }
    conn.close()

    with tarfile.open(KIKU_DB_TAR_PATH) as tf:
        kiku = json.loads(
            gzip.decompress(tf.extractfile("kiku_db_kanji_compact.json.gz").read())
        )

    sim_tsv = defaultdict(set)
    with open(SIMILAR_TSV_PATH, encoding="utf-8") as f:
        for line in f:
            if not line.strip() or line.startswith("#") or line.startswith("kanji_a"):
                continue
            parts = line.strip().split("\t")
            if len(parts) >= 2:
                a, b = parts[0], parts[1]
                sim_tsv[a].add(b)
                sim_tsv[b].add(a)

    return kd_all, kiku, sim_tsv


def component_label(comp: str, kiku: dict, kd_all: dict) -> str:
    if comp in RADICAL_NAMES:
        # Prefer kiku keyword if it's a standard standalone kanji with clean keyword
        if comp in kiku and kiku[comp][4] and kiku[comp][4] != "???" and len(kiku[comp][4]) <= 18:
            return kiku[comp][4]
        return RADICAL_NAMES[comp]
    if comp in kiku and kiku[comp][4] and kiku[comp][4] != "???":
        return kiku[comp][4]
    if comp in kd_all and kd_all[comp]["meanings"]:
        return clean_meaning_str(kd_all[comp]["meanings"][0])[:22]
    return ""


def load_manabi():
    """Return dict expr -> {reading, furigana, meaning, rank, notes}."""
    manabi = {}
    manabi_kanji = set()
    with open(MANABI_CSV_PATH, encoding="utf-8-sig") as f:
        for row_idx, r in enumerate(csv.reader(f)):
            if not r or not r[0].strip():
                continue
            expr = r[0].strip()
            raw_rdg = r[1].strip() if len(r) > 1 else ""
            raw_furi = r[2].strip() if len(r) > 2 else ""
            meaning = html.unescape(r[4].strip()) if len(r) > 4 else ""
            notes = html.unescape(r[14].strip()) if len(r) > 14 else ""
            # Handle multiple readings separated by ・ or /
            rdgs = [
                kata_to_hira(x.strip())
                for x in re.split(r"[・/、,]", raw_rdg)
                if x.strip()
            ]
            # Handle multiple expressions like "何" or "私・僕"
            exprs = [x.strip() for x in re.split(r"[・/]", expr) if x.strip()]
            for raw_ex in exprs:
                if not rdgs:
                    continue
                ex = normalize_manabi_expr(raw_ex, rdgs[0])
                if not ex:
                    continue
                ks = extract_word_kanji(ex)
                manabi_kanji.update(ks)
                if ks and ex not in manabi:
                    furi_raw = raw_furi.split("・")[0].strip() if raw_furi else ""
                    furi_clean = re.sub(r"[\(（](?:する|な|の|に|だ|と|を|が)[\)）]", "", furi_raw)
                    if "(" in furi_clean or ")" in furi_clean or "（" in furi_clean:
                        furi_clean = ""
                    # A reading goes over everything back to the last space: こ in 閉[と]じ込[こ]める is じ込's
                    furi_clean = re.sub(r"(\][ぁ-ん]+)(?=[一-鿿]+\[)", r"\1 ", furi_clean)
                    manabi[ex] = {
                        "expr": ex,
                        "primary_reading": rdgs[0],
                        "readings": rdgs,
                        "furigana": furi_clean,
                        "meaning": meaning,
                        "rank": row_idx + 1,
                        "notes": notes,
                    }
    return manabi, manabi_kanji


def load_jpdb_freq():
    """
    Parse JPDB v2.2 freq zip.
    Returns:
      kanji_freq[(expr, reading)] -> best non-kana-only rank
      expr_best_freq[expr] -> best non-kana-only rank
      expr_kana_freq[expr] -> best kana-only (㋕) rank
    """
    kanji_freq = {}
    expr_best_freq = {}
    expr_kana_freq = {}
    with zipfile.ZipFile(JPDB_ZIP_PATH) as zf:
        entries = json.loads(zf.read("term_meta_bank_1.json"))

    for item in entries:
        if len(item) < 3 or item[1] != "freq":
            continue
        expr = item[0]
        meta = item[2]
        reading = ""
        if isinstance(meta, dict):
            if "frequency" in meta and isinstance(meta["frequency"], dict):
                reading = kata_to_hira(meta.get("reading", ""))
                val = meta["frequency"].get("value")
                disp = str(meta["frequency"].get("displayValue", ""))
            else:
                val = meta.get("value")
                disp = str(meta.get("displayValue", ""))
        else:
            continue
        if not isinstance(val, int):
            continue
        is_kana_form = "㋕" in disp
        if is_kana_form:
            prev = expr_kana_freq.get(expr)
            if prev is None or val < prev:
                expr_kana_freq[expr] = val
        else:
            prev = expr_best_freq.get(expr)
            if prev is None or val < prev:
                expr_best_freq[expr] = val
            if reading:
                key = (expr, reading)
                prev_k = kanji_freq.get(key)
                if prev_k is None or val < prev_k:
                    kanji_freq[key] = val
    return kanji_freq, expr_best_freq, expr_kana_freq


def parse_jmdict(
    target_kanji: set[str], manabi: dict, jpdb_pair: dict, jpdb_expr: dict, jpdb_kana: dict, jiten_pair: dict
):
    """
    Parse JMdict_e.gz and extract clean modern candidate vocabulary words whose kanji
    are 100% contained in `target_kanji`.
    """
    BAD_KE_INF = {"rK", "sK", "iK", "oK", "ateji"}
    BAD_MISC = {"arch", "obs", "obsc", "vulg", "derog", "rare", "dated", "hist"}
    PRIORITY_SCORE = {
        "ichi1": 1000,
        "spec1": 1200,
        "news1": 1500,
        "gai1": 2000,
        "ichi2": 4000,
        "spec2": 4000,
        "news2": 6000,
        "gai2": 8000,
    }

    # Map expr -> best aggregated candidate record
    vocab_map = {}
    # Map expr -> every entry for it, in JMdict order
    entries_by_expr = defaultdict(list)

    with gzip.open(JMDICT_GZ_PATH, "rb") as gz:
        context = ET.iterparse(gz, events=("end",))
        for event, elem in context:
            if elem.tag != "entry":
                continue

            # Extract kanji elements
            k_eles = []
            for ke in elem.findall("k_ele"):
                keb = ke.findtext("keb")
                if not keb:
                    continue
                ke_infs = {x.text for x in ke.findall("ke_inf") if x.text}
                ke_pris = [x.text for x in ke.findall("ke_pri") if x.text]
                k_eles.append((keb, ke_infs, ke_pris))

            if not k_eles:
                elem.clear()
                continue

            # Extract reading elements
            r_eles = []
            for re_el in elem.findall("r_ele"):
                reb = re_el.findtext("reb")
                if not reb:
                    continue
                if re_el.find("re_nokanji") is not None:
                    continue
                re_infs = {x.text for x in re_el.findall("re_inf") if x.text}
                if "ok" in re_infs or "ik" in re_infs or "sk" in re_infs or "rk" in re_infs:
                    continue
                re_restrs = {x.text for x in re_el.findall("re_restr") if x.text}
                re_pris = [x.text for x in re_el.findall("re_pri") if x.text]
                r_eles.append((reb, re_restrs, re_pris))

            if not r_eles:
                elem.clear()
                continue

            # Extract senses
            senses = elem.findall("sense")
            all_misc = set()
            first_sense_misc = set()
            is_uk_primary = False
            gloss_groups = []
            pos_tags = []
            for s_idx, s in enumerate(senses):
                s_misc = {x.text for x in s.findall("misc") if x.text}
                all_misc.update(s_misc)
                if s_idx == 0:
                    first_sense_misc = s_misc
                    if "uk" in s_misc:
                        is_uk_primary = True
                    pos_tags = [x.text for x in s.findall("pos") if x.text]
                # Skip archaic/obsolete senses when building gloss
                if s_misc & {"arch", "obs", "obsc"} and s_idx > 0:
                    continue
                glosses = [g.text.strip() for g in s.findall("gloss") if g.text and g.text.strip()]
                if glosses:
                    gloss_groups.append(glosses[:3])

            if not gloss_groups:
                elem.clear()
                continue

            is_bad_misc = bool(first_sense_misc & BAD_MISC)
            is_bad_all = bool(first_sense_misc & {"arch", "obs", "vulg", "derog"})

            # Format clean main definition (top 2 senses, concise) and fuller glossary
            main_parts = []
            for gg in gloss_groups[:2]:
                main_parts.append(", ".join(gg[:3]))
            main_def = "; ".join(main_parts)
            full_glossary = "<br>".join(
                f"{i+1}. " + "; ".join(gg) for i, gg in enumerate(gloss_groups[:5])
            )

            # Evaluate each kanji form
            for k_idx, (keb, ke_infs, ke_pris) in enumerate(k_eles):
                ks = extract_word_kanji(keb)
                if not ks:
                    continue
                # Strict check: all kanji must be in our target set
                if not all(k in target_kanji for k in ks):
                    continue
                # Skip very long expressions (> 6 chars) or non-standard punctuation
                if len(keb) > 6 or any(c in keb for c in "・、。！？（）()[]「」〜～…"):
                    continue
                # Check kanji-form quality
                is_rare_form = bool(ke_infs & BAD_KE_INF) or (k_idx >= 2 and keb not in manabi)
                if is_rare_form and keb not in manabi:
                    # Only allow if it has decent JPDB rank as a kanji form
                    if jpdb_expr.get(keb, 999999) > 30000:
                        continue

                # Gather valid readings for this keb
                valid_rdgs = []
                for reb, re_restrs, re_pris in r_eles:
                    if re_restrs and keb not in re_restrs:
                        continue
                    hira = kata_to_hira(reb)
                    if hira not in valid_rdgs:
                        valid_rdgs.append(hira)
                if not valid_rdgs:
                    continue

                # Rank readings by JPDB pair freq so the most natural reading is primary
                orig_idx = {r: idx for idx, r in enumerate(valid_rdgs)}
                valid_rdgs.sort(
                    key=lambda r: (
                        jpdb_pair.get((keb, r), 9999999),
                        orig_idx[r],
                    )
                )
                primary_rdg = valid_rdgs[0]

                # Compute priority / frequency rank
                j_rank = jpdb_pair.get((keb, primary_rdg)) or jpdb_expr.get(keb)
                kana_rank = jpdb_kana.get(keb)

                # Detect heavily kana-preferred words (skip unless in Manabi or rare fallback)
                kana_dominant = False
                if is_uk_primary and keb not in manabi:
                    if j_rank is None or j_rank > 12000:
                        kana_dominant = True
                if kana_rank is not None and j_rank is not None and kana_rank * 6 < j_rank and j_rank > 4000 and keb not in manabi:
                    kana_dominant = True

                # JMdict priority estimate
                jm_pri = 999999
                for p in ke_pris:
                    if p in PRIORITY_SCORE:
                        jm_pri = min(jm_pri, PRIORITY_SCORE[p])
                    elif p.startswith("nf") and p[2:].isdigit():
                        jm_pri = min(jm_pri, int(p[2:]) * 500)

                in_manabi = keb in manabi
                # Quality tier: 0=Manabi, 1=High-freq modern, 2=Standard JMdict, 3=Fallback
                if in_manabi:
                    tier = 0
                elif not is_bad_misc and not kana_dominant and (j_rank is not None and j_rank <= 25000 or jm_pri <= 10000):
                    tier = 1
                elif not is_bad_all and not kana_dominant:
                    tier = 2
                else:
                    tier = 3

                eff_freq = j_rank if j_rank is not None else (jm_pri * 2 if jm_pri < 999999 else 150000)

                # The XML parser turns codes like &sK; into their full text, so match that. The
                # codes in BAD_KE_INF, BAD_MISC and the checks for "uk" and "ok" never match, but
                # making them match would change which words are chosen. Ateji spellings are normal.
                is_irregular = bool(ke_infs - {"ateji (phonetic) reading"})
                entries_by_expr[keb].append(
                    {
                        "primary_reading": primary_rdg,
                        "readings": valid_rdgs,
                        "is_irregular": is_irregular,
                        "tier": tier,
                        "eff_freq": eff_freq,
                        "main_def": main_def,
                        "glossary": full_glossary,
                        "pos": pos_tags[:2],
                        "is_marked_common": not {"news1", "ichi1", "spec1"}.isdisjoint(ke_pris),
                    }
                )

                rec = vocab_map.get(keb)
                if rec is None:
                    vocab_map[keb] = {
                        "expr": keb,
                        "primary_reading": primary_rdg,
                        "readings": list(valid_rdgs),
                        "kanji": ks,
                        "jpdb_rank": j_rank,
                        "jm_pri": jm_pri,
                        "eff_freq": eff_freq,
                        "tier": tier,
                        "in_manabi": in_manabi,
                        "manabi_rank": manabi[keb]["rank"] if in_manabi else None,
                        "is_uk": is_uk_primary or kana_dominant,
                        "is_bad_misc": is_bad_misc,
                        "pos": pos_tags[:2],
                    }
                else:
                    # Merge readings from homograph JMdict entries so typing ANY valid reading passes!
                    for r in valid_rdgs:
                        if r not in rec["readings"]:
                            rec["readings"].append(r)
                    # Keep the more frequent / cleaner entry's primary reading
                    if (tier, eff_freq) < (rec["tier"], rec["eff_freq"]):
                        rec["primary_reading"] = primary_rdg
                        rec["jpdb_rank"] = j_rank
                        rec["jm_pri"] = jm_pri
                        rec["eff_freq"] = eff_freq
                        rec["tier"] = tier
                        rec["is_uk"] = is_uk_primary or kana_dominant
                        rec["is_bad_misc"] = is_bad_misc

            elem.clear()

    # Entries can share a spelling: 虹 (にじ) is also a search-only form of 二次 ("second").
    # Take the meaning from an entry with the word's reading, then one where the spelling is
    # regular, if there is one.
    for expr, entries in entries_by_expr.items():
        rec = vocab_map[expr]
        # An entry whose reading JPDB doesn't rank takes the rank of its spelling, so 響き (どよめき)
        # ties with 響き (ひびき) and comes first. Another reading takes its place only if JPDB and
        # Jiten both rank it higher: JPDB alone would make 如く しく, and Jiten alone 翻す こぼす.
        # Words are still chosen by the first reading, as changing that would drop published words.
        rec["choice_reading"] = rec["primary_reading"]
        top = min((e["tier"], e["eff_freq"]) for e in entries)
        ranks = {
            e["primary_reading"]: [pair.get((expr, e["primary_reading"]), float("inf")) for pair in (jpdb_pair, jiten_pair)]
            for e in entries
            if (e["tier"], e["eff_freq"]) == top
        }
        first = ranks[rec["primary_reading"]]
        higher = [r for r, (jpdb, jiten) in ranks.items() if jpdb < first[0] and jiten < first[1]]
        rec["primary_reading"] = READING_FIXES.get(expr) or min(higher, key=ranks.get, default=rec["primary_reading"])
        reading = manabi[expr]["primary_reading"] if expr in manabi else rec["primary_reading"]
        best = min(
            entries,
            key=lambda e: (reading not in e["readings"], e["is_irregular"], e["tier"], e["eff_freq"]),
        )
        rec["main_def"] = best["main_def"]
        rec["glossary"] = best["glossary"]
        rec["pos"] = best["pos"]
        rec["is_marked_common"] = any(e["is_marked_common"] for e in entries if reading in e["readings"])

    # Overlay Manabi's clean meanings & readings where present
    for expr, m in manabi.items():
        ks = extract_word_kanji(expr)
        if not ks or not all(k in target_kanji for k in ks):
            continue
        if expr in vocab_map:
            rec = vocab_map[expr]
            rec["in_manabi"] = True
            rec["manabi_rank"] = m["rank"]
            rec["tier"] = 0
            # Prefer Manabi's clean learner meaning, keep JMdict in glossary
            if m["meaning"]:
                rec["main_def"] = m["meaning"]
            # Ensure all Manabi readings are accepted, keeping Manabi primary first
            merged_r = list(m["readings"])
            for r in rec["readings"]:
                if r not in merged_r:
                    merged_r.append(r)
            rec["readings"] = merged_r
            rec["primary_reading"] = rec["choice_reading"] = merged_r[0]
            if m["furigana"]:
                rec["manabi_furigana"] = m["furigana"]
            if m["notes"]:
                rec["manabi_notes"] = m["notes"]
        else:
            j_rank = jpdb_expr.get(expr)
            vocab_map[expr] = {
                "expr": expr,
                "primary_reading": m["primary_reading"],
                "choice_reading": m["primary_reading"],
                "readings": list(m["readings"]),
                "main_def": m["meaning"],
                "glossary": m["meaning"],
                "kanji": ks,
                "jpdb_rank": j_rank,
                "jm_pri": 500,
                "eff_freq": j_rank if j_rank is not None else m["rank"] * 5,
                "tier": 0,
                "in_manabi": True,
                "manabi_rank": m["rank"],
                "is_uk": False,
                "is_bad_misc": False,
                "pos": [],
                "manabi_furigana": m["furigana"],
                "manabi_notes": m["notes"],
            }

    return vocab_map


def build_kanji_metadata(target_kanji: set[str], kd_all: dict, kiku: dict, sim_tsv: dict):
    """Build rich per-kanji records: keywords, accepted meanings, ranked readings, components, twins."""
    kanji_info = {}

    # 1. Precompute raw components and component inverse index for shared-component twins
    comp_to_kanji = defaultdict(set)
    GENERIC_RADICALS = {
        "一", "二", "十", "口", "日", "月", "木", "水", "火", "土", "人", "亻",
        "氵", "扌", "艹", "⺾", "言", "糸", "金", "女", "心", "忄", "⻌", "辶",
        "阝", "⻖", "⻏", "宀", "广", "彳", "目", "石", "禾", "米", "竹", "⺮",
        "貝", "車", "馬", "魚", "鳥", "食", "⻞", "衣", "衤", "示", "礻", "山",
        "田", "手", "足", "力", "刀", "刂", "厂", "尸", "疒", "雨", "門", "頁",
        "犬", "犭", "⺨", "灬", "冫", "八", "儿", "又", "寸", "小", "大", "白",
        "王", "立", "耳", "虫", "舟", "走", "見", "欠", "攵", "攴", "斤", "戈",
        "弓", "巾", "皿", "穴", "羽", "羊", "隹", "鬼", "革", "骨", "音", "風",
    }

    for k in target_kanji:
        kk = kiku.get(k)
        comps = [c for c in (kk[0] if kk else []) if c != k]
        for c in comps:
            comp_to_kanji[c].add(k)

    for k in target_kanji:
        kd = kd_all[k]
        kk = kiku.get(k)
        raw_kw = (kk[4] if kk and kk[4] and kk[4] not in ("???", "missing") else "").strip()
        kw = clean_meaning_str(raw_kw)
        if kw.lower().startswith("to ") and len(kw) > 4:
            kw = kw[3:].strip()
        # If keyword is overly verbose or contains non-ASCII (e.g. "archaic の", "turn back to how it was"),
        # prefer the first clean concise KANJIDIC2 meaning!
        if (not kw or len(kw) > 20 or not kw.isascii()) and kd["meanings"]:
            for km in kd["meanings"]:
                ckm = clean_meaning_str(km)
                if ckm.lower().startswith("to ") and len(ckm) > 4:
                    ckm = ckm[3:].strip()
                if ckm and len(ckm) <= 20 and ckm.isascii() and "radical" not in ckm.lower():
                    kw = ckm
                    break
        if not kw and kd["meanings"]:
            kw = clean_meaning_str(kd["meanings"][0])

        # Build clean accepted meanings list
        accepted_m = []
        seen_m = set()

        def add_meaning(m_raw: str):
            s = clean_meaning_str(m_raw)
            if not s or "radical (no." in s.lower() or len(s) > 36:
                return
            # Split comma/semicolon short glosses
            parts = [p.strip() for p in re.split(r"[;/]", s) if p.strip()]
            for p in parts:
                if len(p) > 32 or not re.search(r"[a-zA-Z]", p) or not p.isascii():
                    continue
                low = p.lower()
                # Add bare verb form without leading "to " and bare root without trailing " to"/" of"
                candidates = [p]
                if low.startswith("to ") and len(p) > 4:
                    candidates.append(p[3:].strip())
                if low.endswith(" to") and len(p) > 4:
                    candidates.append(p[:-3].strip())
                for cand in candidates:
                    clow = cand.lower()
                    if clow not in seen_m and len(cand) >= 2:
                        seen_m.add(clow)
                        accepted_m.append(cand)

        add_meaning(kw)
        add_meaning(raw_kw)
        for m in kd["meanings"]:
            add_meaning(m)
        if kk and kk[3]:
            for m in kk[3][:8]:
                if len(accepted_m) >= 12:
                    break
                add_meaning(m)
        accepted_m = accepted_m[:12]

        # Build clean readings (On'yomi + Kun'yomi + real-world corpus %)
        on_hira = []
        for r in kd["on"]:
            h = kata_to_hira(r.strip("-"))
            if h and h not in on_hira:
                on_hira.append(h)

        kun_entries = []  # (stem, full, raw_display)
        kun_stems = set()
        kun_fulls = set()
        for r in kd["kun"]:
            cleaned = r.strip("-")
            if not cleaned:
                continue
            if "." in cleaned:
                stem, okuri = cleaned.split(".", 1)
                full = stem + okuri
                disp = f"{stem}({okuri})"
            else:
                stem = cleaned
                full = cleaned
                disp = cleaned
            stem_h = kata_to_hira(stem)
            full_h = kata_to_hira(full)
            if stem_h:
                kun_entries.append((stem_h, full_h, disp))
                kun_stems.add(stem_h)
                kun_fulls.add(full_h)

        # Parse kiku corpus usage percentages
        corpus_rdgs = []
        if kk and kk[5]:
            for item in kk[5]:
                r = kata_to_hira(item.get("reading", "").strip())
                pct_str = item.get("percentage", "").replace("%", "").strip()
                pct = int(pct_str) if pct_str.isdigit() else 0
                if r:
                    corpus_rdgs.append((r, pct))

        # Classify and rank display readings
        display_rdgs = []
        seen_disp = set()
        on_set = set(on_hira)

        def is_sokuon_artifact(r: str) -> bool:
            return r == "っ" or (r.endswith("っ") and r not in on_set and r not in kun_stems)

        for r, pct in corpus_rdgs:
            if is_sokuon_artifact(r):
                continue
            if pct < 3 and len(display_rdgs) >= 3:
                continue
            if r in seen_disp:
                continue
            if r in on_set:
                kind = "on"
                label = r
            elif r in kun_stems or r in kun_fulls:
                kind = "kun"
                # Find nice okurigana display if stem
                match_disp = next((d for st, fl, d in kun_entries if st == r or fl == r), r)
                label = match_disp
            else:
                # Could be rendaku or compound reading; only keep if high pct >= 10
                if pct < 10:
                    continue
                kind = "on" if len(r) <= 2 else "kun"
                label = r
            seen_disp.add(r)
            display_rdgs.append({"reading": r, "label": label, "kind": kind, "pct": pct})
            if len(display_rdgs) >= 5:
                break

        # Fallback if corpus readings were sparse (e.g., rare Joyo kanji)
        if not display_rdgs:
            for r in on_hira[:2]:
                if r not in seen_disp:
                    seen_disp.add(r)
                    display_rdgs.append({"reading": r, "label": r, "kind": "on", "pct": 0})
            for st, fl, d in kun_entries[:2]:
                if st not in seen_disp:
                    seen_disp.add(st)
                    display_rdgs.append({"reading": st, "label": d, "kind": "kun", "pct": 0})

        # Ensure at least one ON and one KUN are visible in display if both exist and high-ish
        if on_hira and not any(x["kind"] == "on" for x in display_rdgs) and len(display_rdgs) < 5:
            r = on_hira[0]
            if r not in seen_disp:
                seen_disp.add(r)
                display_rdgs.append({"reading": r, "label": r, "kind": "on", "pct": 0})

        primary_reading = display_rdgs[0]["reading"] if display_rdgs else (on_hira[0] if on_hira else (kun_entries[0][0] if kun_entries else ""))

        # AcceptedReadings: generous & fair (all display readings + major corpus >=5% + top 3 on + top 4 kun stems & fulls)
        accepted_r = []
        seen_ar = set()

        def add_ar(r: str):
            r = kata_to_hira(r.strip())
            if r and r != "っ" and not r.endswith("っ") and r not in seen_ar:
                seen_ar.add(r)
                accepted_r.append(r)

        add_ar(primary_reading)
        for d in display_rdgs:
            add_ar(d["reading"])
        for r, pct in corpus_rdgs:
            if pct >= 5:
                add_ar(r)
        for r in on_hira[:3]:
            add_ar(r)
        for st, fl, _ in kun_entries[:4]:
            add_ar(st)
            if fl != st and len(fl) <= 5:
                add_ar(fl)

        comps = [c for c in (kk[0] if kk else []) if c != k]
        comp_objs = [
            {"glyph": c, "name": component_label(c, kiku, kd_all)} for c in comps
        ]

        kanji_info[k] = {
            "kanji": k,
            "keyword": kw,
            "accepted_meanings": accepted_m,
            "primary_reading": primary_reading,
            "accepted_readings": accepted_r,
            "display_readings": display_rdgs,
            "on_readings": on_hira,
            "kun_readings": [d for _, _, d in kun_entries[:5]],
            "strokes": kd["strokes"],
            "grade": kd["grade"],
            "is_joyo": kd["grade"] in (1, 2, 3, 4, 5, 6, 8),
            "jiten_rank": kd["jiten_rank"] if kd["jiten_rank"] is not None else 99999,
            "components": comps,
            "component_objs": comp_objs,
            "twins": [],  # populated next
        }

    # 2. Build symmetric visual twin lists (WK visually similar + shared phonetic/body component)
    primary_twins = defaultdict(set)
    for k in target_kanji:
        kk = kiku.get(k)
        if kk and kk[8]:
            for s in kk[8]:
                if s in target_kanji and s != k:
                    primary_twins[k].add(s)
                    primary_twins[s].add(k)
        for s in sim_tsv.get(k, ()):
            if s in target_kanji and s != k:
                primary_twins[k].add(s)
                primary_twins[s].add(k)
    # Also ensure every hand-curated ATOMIC_DIFF_NOTES pair is linked
    for a, b in list(ATOMIC_DIFF_NOTES.keys()):
        if a in target_kanji and b in target_kanji:
            primary_twins[a].add(b)
            primary_twins[b].add(a)

    for k in target_kanji:
        info = kanji_info[k]
        p_set = primary_twins[k]
        # Secondary shared-component candidates (sharing a distinctive body/phonetic component)
        sec_scores = Counter()
        for c in info["components"]:
            if c in GENERIC_RADICALS:
                continue
            mates = comp_to_kanji.get(c, set())
            if 2 <= len(mates) <= 18:
                for m in mates:
                    if m != k and m not in p_set and m in target_kanji:
                        # Prefer close stroke count (visually confusable!)
                        s_diff = abs(kanji_info[m]["strokes"] - info["strokes"])
                        if s_diff <= 5:
                            sec_scores[m] += 10 - s_diff

        scored = []
        for t in p_set:
            # Prefer twins that share a component or have a curated note + high frequency
            shared = set(info["components"]) & set(kanji_info[t]["components"])
            has_note = (k, t) in ATOMIC_DIFF_NOTES or (t, k) in ATOMIC_DIFF_NOTES
            score = 1000 + (200 if has_note else 0) + len(shared) * 120 - kanji_info[t]["jiten_rank"] * 0.05
            scored.append((score, t, True))
        for t, sc in sec_scores.items():
            score = 200 + sc * 30 - kanji_info[t]["jiten_rank"] * 0.05
            scored.append((score, t, False))

        scored.sort(key=lambda x: -x[0])
        # Keep top 5 twins for UI contrast, and keep full primary twin set for spacing
        info["twins_ui"] = [t for _, t, _ in scored[:5]]
        info["twins_spacing"] = set([t for _, t, is_p in scored if is_p] + [t for _, t, _ in scored[:4]])

    return kanji_info


def order_kanji_anti_blindness(kanji_info: dict, min_twin_gap: int = 25):
    """
    Order kanji frequency-first (Jiten rank) while respecting:
    1. Component prerequisites (when component A is a curriculum kanji of B, A precedes B,
       with cycle-breaking and bounded pull-forward so rare phonetic components don't drag
       obscure kanji ahead of Level 1 basics unless genuinely useful).
    2. Anti-interference visual-twin spacing (avoid placing visual twins within `min_twin_gap`
       kanji of each other).
    """
    all_k = set(kanji_info.keys())

    # Build component prerequisite DAG: A -> B means A should come before B.
    # Smart sentence-friendly rule: enforce component prerequisite whenever component A
    # is reasonably common relative to B (`rank(A) <= max(rank(B) * 3, 350)` and `<= 1800`,
    # or `rank(A) <= rank(B) + 500`), so common building blocks (`目`->`見`, `口`->`言`,
    # `田`+`心`->`思`, `門`+`日`->`間`, `寺`->`時`/`持`/`待`/`特`, `青`->`情`/`静`/`精`/`晴`)
    # ALWAYS come first without dragging rare filler kanji like `丁` (#796) ahead of
    # core anime sentence starters like `何` (#5)!
    prereqs = defaultdict(set)
    dependents = defaultdict(set)
    for k, info in kanji_info.items():
        k_rank = info["jiten_rank"]
        for c in info["components"]:
            if c in all_k and c != k:
                c_rank = kanji_info[c]["jiten_rank"]
                if c_rank <= min(1800, max(k_rank * 2, 200)) or (k_rank > 200 and c_rank <= k_rank + 500):
                    prereqs[k].add(c)
                    dependents[c].add(k)

    # Break any cycles in component graph by removing edges pointing from rarer -> more frequent
    # (standard DFS cycle removal)
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {k: WHITE for k in all_k}
    edges_to_drop = []

    def dfs(u):
        color[u] = GRAY
        for v in list(dependents[u]):
            if color[v] == GRAY:
                # Cycle detected: drop edge u -> v
                edges_to_drop.append((u, v))
            elif color[v] == WHITE:
                dfs(v)
        color[u] = BLACK

    for k in sorted(all_k, key=lambda x: kanji_info[x]["jiten_rank"]):
        if color[k] == WHITE:
            dfs(k)

    for u, v in edges_to_drop:
        dependents[u].discard(v)
        prereqs[v].discard(u)

    # Propagate effective priority rank upward to prerequisites so components arrive right before
    # the first common kanji that needs them!
    eff_rank = {k: float(kanji_info[k]["jiten_rank"]) for k in all_k}
    # Topological order (reverse) for DP
    in_deg = {k: len(prereqs[k]) for k in all_k}
    topo = []
    q = [k for k in all_k if in_deg[k] == 0]
    while q:
        u = q.pop()
        topo.append(u)
        for v in dependents[u]:
            in_deg[v] -= 1
            if in_deg[v] == 0:
                q.append(v)

    for u in reversed(topo):
        if dependents[u]:
            child_min = min(eff_rank[v] for v in dependents[u])
            # Pull component slightly ahead of its earliest dependent
            eff_rank[u] = min(eff_rank[u], child_min - 0.1)

    # Greedy priority scheduler with anti-interference twin cooldown
    rem_prereqs = {k: len(prereqs[k]) for k in all_k}
    ready = set(k for k in all_k if rem_prereqs[k] == 0)

    ordered = []
    placed_pos = {}

    for pos in range(len(all_k)):
        # Evaluate ready candidates
        # Sort ready by (eff_rank, jiten_rank)
        sorted_ready = sorted(ready, key=lambda x: (eff_rank[x], kanji_info[x]["jiten_rank"]))

        chosen = None
        # First pass: pick highest-priority kanji with all placed twins at distance >= min_twin_gap
        for cand in sorted_ready:
            twins = kanji_info[cand]["twins_spacing"]
            ok = True
            for t in twins:
                tp = placed_pos.get(t)
                if tp is not None and (pos - tp) < min_twin_gap:
                    ok = False
                    break
            if ok:
                chosen = cand
                break

        # Fallback: if every ready kanji has a recent twin, pick the one maximizing min twin distance
        # (with priority tie-breaker)
        if chosen is None:
            best_key = None
            for cand in sorted_ready[:40]:
                twins = kanji_info[cand]["twins_spacing"]
                dists = [pos - placed_pos[t] for t in twins if t in placed_pos]
                min_d = min(dists) if dists else 9999
                key = (-min_d, eff_rank[cand], kanji_info[cand]["jiten_rank"])
                if best_key is None or key < best_key:
                    best_key = key
                    chosen = cand

        ordered.append(chosen)
        placed_pos[chosen] = pos
        ready.remove(chosen)
        for dep in dependents[chosen]:
            rem_prereqs[dep] -= 1
            if rem_prereqs[dep] == 0:
                ready.add(dep)

    return ordered, placed_pos, prereqs


def select_vocab_per_kanji(ordered_kanji: list[str], kanji_pos: dict, kanji_info: dict, vocab_map: dict):
    """
    Strict kanji-locked i+1 vocabulary pairing:
    Every word is placed at the position of its LAST-introduced kanji (`unlock_pos`).
    For each kanji, pick 2-4 crisp, modern, high-frequency words covering its main readings.
    """
    # Group candidate words by unlock_pos (index of last kanji in the word)
    unlocked_at = defaultdict(list)
    for expr, rec in vocab_map.items():
        ks = rec["kanji"]
        if not ks:
            continue
        upos = max(kanji_pos[k] for k in ks)
        unlocked_at[upos].append(rec)

    selected_by_kanji_pos = defaultdict(list)
    used_words = set()
    kanji_word_count = Counter()  # how many selected words contain each kanji (including later words)

    for pos, k in enumerate(ordered_kanji):
        cands = unlocked_at.get(pos, [])
        if not cands:
            continue

        info = kanji_info[k]
        target_rdgs = [d["reading"] for d in info["display_readings"][:3]]

        def word_score(rec, covered_rdgs):
            # Lower score is better
            tier = rec["tier"]
            # Penalize single-kanji words that are identical to the kanji unless it's super common standalone
            is_single_same = (rec["expr"] == k)
            eff = rec["eff_freq"]
            if rec["in_manabi"]:
                base = rec["manabi_rank"] * 0.8
            else:
                base = 3000 + eff

            # Sweet spot length: 2-3 chars (classic vocab compound or verb/adj)
            l = len(rec["expr"])
            len_pen = 0 if l in (2, 3) else (400 if l == 4 else (1200 if l == 1 else 2500))
            if is_single_same and not rec["in_manabi"] and eff > 1500:
                len_pen += 3000

            # Reading coverage bonus: reward covering a major reading of `k` not yet covered!
            rdg = rec["choice_reading"]
            rdg_bonus = 0
            matched_r = None
            for idx, tr in enumerate(target_rdgs):
                if tr and tr in rdg:
                    matched_r = tr
                    if tr not in covered_rdgs:
                        rdg_bonus = -1800 if idx == 0 else -1100
                    break

            # Slight bonus for 2-kanji compounds where partner kanji was learned relatively recently
            # (reinforces existing kanji!)
            return (tier, base + len_pen + rdg_bonus), matched_r

        # Target 3 words per kanji (up to 4 if Manabi core words are waiting, 2 minimum if scarce)
        chosen = []
        covered_rdgs = set()
        remaining = [c for c in cands if c["expr"] not in used_words]

        # Decide cap: 3 by default, 4 if there are multiple Manabi core words unlocked here!
        manabi_here = sum(1 for c in remaining if c["in_manabi"])
        target_n = 4 if manabi_here >= 3 else 3

        while len(chosen) < target_n and remaining:
            best_idx = None
            best_key = None
            best_mr = None
            for idx, c in enumerate(remaining):
                # Avoid selecting tier 3 (archaic/uk) unless we have < 2 words so far
                if c["tier"] >= 3 and len(chosen) >= 2:
                    continue
                # Avoid picking 2 words with identical primary reading (homophones) on same kanji
                if any(c["choice_reading"] == x["choice_reading"] for x in chosen) and len(remaining) > 2:
                    continue
                key, mr = word_score(c, covered_rdgs)
                if best_key is None or key < best_key:
                    best_key = key
                    best_idx = idx
                    best_mr = mr
            if best_idx is None:
                break
            pick = remaining.pop(best_idx)
            chosen.append(pick)
            used_words.add(pick["expr"])
            if best_mr:
                covered_rdgs.add(best_mr)
            for ck in pick["kanji"]:
                kanji_word_count[ck] += 1

        # Enrich chosen words with furigana and unlock kanji info
        for pick in chosen:
            if not pick.get("manabi_furigana"):
                pick["furigana"] = make_furigana(pick["expr"], pick["primary_reading"])
            else:
                pick["furigana"] = pick["manabi_furigana"]
            pick["unlock_kanji"] = k
            pick["unlock_pos"] = pos
            selected_by_kanji_pos[pos].append(pick)

    # Second pass: for any kanji that STILL got 0 words at its own unlock_pos (usually very first
    # few kanji like 乙 or rare Joyo kanji whose only words need a slightly later kanji — wait,
    # if a word needs a later kanji it can't unlock early, so we only check if a later word already
    # contains `k`; if `kanji_word_count[k] == 0`, add 1-2 words from the earliest pos where a word
    # containing `k` becomes kanji-locked!).
    zero_word_kanji = [k for k in ordered_kanji if kanji_word_count[k] == 0]
    if zero_word_kanji:
        zero_set = set(zero_word_kanji)
        # Map each zero_kanji -> candidate words containing it (anywhere) sorted by (unlock_pos, tier, eff_freq)
        by_zk = defaultdict(list)
        for expr, rec in vocab_map.items():
            if expr in used_words:
                continue
            hit = [k for k in rec["kanji"] if k in zero_set]
            if not hit:
                continue
            upos = max(kanji_pos[k] for k in rec["kanji"])
            for zk in hit:
                by_zk[zk].append((upos, rec["tier"], rec["eff_freq"], rec))
        for zk in zero_word_kanji:
            opts = sorted(by_zk.get(zk, []), key=lambda x: (x[1] >= 3, x[0], x[2]))
            added = 0
            for upos, _, _, rec in opts:
                if rec["expr"] in used_words:
                    continue
                if not rec.get("manabi_furigana"):
                    rec["furigana"] = make_furigana(rec["expr"], rec["primary_reading"])
                else:
                    rec["furigana"] = rec["manabi_furigana"]
                rec["unlock_kanji"] = ordered_kanji[upos]
                rec["unlock_pos"] = upos
                selected_by_kanji_pos[upos].append(rec)
                used_words.add(rec["expr"])
                for ck in rec["kanji"]:
                    kanji_word_count[ck] += 1
                added += 1
                if added >= 2:
                    break

    return selected_by_kanji_pos, kanji_word_count


def add_common_words(selected_by_pos: dict, kanji_pos: dict, vocab_map: dict) -> dict[int, list[dict]]:
    """
    The common words the limit on words per kanji leaves out (何, 時, 思い出す), by unlock position:
    every Manabi word, and the rest of JPDB's top COMMON_RANK. Another spelling of a word that has
    a card gets none, nor does a phrase, as its words are taught on their own.
    """
    kanji_by_reading = defaultdict(list)
    used = set()
    for words in selected_by_pos.values():
        for w in words:
            used.add(w["expr"])
            kanji_by_reading[w["primary_reading"]].append(set(w["kanji"]))

    def is_common(rec):
        if rec["in_manabi"]:
            return True
        is_phrase = any(p.startswith("expressions") for p in rec["pos"])
        return rec["tier"] <= 1 and not is_phrase and (rec["jpdb_rank"] or float("inf")) <= COMMON_RANK

    common = [rec for expr, rec in vocab_map.items() if expr not in used and rec["kanji"] and is_common(rec)]
    added = defaultdict(list)
    for rec in sorted(common, key=lambda r: (not r["in_manabi"], r["manabi_rank"] or r["jpdb_rank"])):
        ks = set(rec["kanji"])
        others = kanji_by_reading[rec["primary_reading"]]
        if any(ks <= o or o <= ks for o in others):
            continue
        others.append(ks)
        rec["furigana"] = rec.get("manabi_furigana") or make_furigana(rec["expr"], rec["primary_reading"])
        added[max(kanji_pos[k] for k in ks)].append(rec)
    return added


def drop_rare_words(
    words_by_pos: list[dict[int, list[dict]]], kanji_info: dict, jiten_pair: dict, jiten_expr: dict
) -> None:
    """
    Take out the words rarer than RARE_RANK in both JPDB and Jiten, the rarest first. Both lists are
    mostly fiction, so words JMdict marks as common stay. So do Manabi's, each kanji's most common
    word, the only word with a reading its kanji has 10% of the time or more, and two words for each kanji.
    """
    positions = sorted(set().union(*words_by_pos))
    words = [w for pos in positions for by_pos in words_by_pos for w in by_pos.get(pos, [])]

    def rank(w):
        jiten = jiten_pair.get((w["expr"], kata_to_hira(w["primary_reading"]))) or jiten_expr.get(w["expr"])
        return min(w["jpdb_rank"] or float("inf"), jiten or float("inf"))

    def main_readings(w):
        reading = kata_to_hira(w["primary_reading"])
        return {
            (k, r["reading"])
            for k in w["kanji"]
            for r in kanji_info[k]["display_readings"]
            if (r.get("pct") or 0) >= 10 and r["reading"] in reading
        }

    words_left = Counter(k for w in words for k in set(w["kanji"]))
    readings_left = Counter(r for w in words for r in main_readings(w))
    kept = set(KEPT_WORDS)
    for k in words_left:
        kept.add(min((w for w in words if k in w["kanji"]), key=rank)["expr"])

    dropped = set()
    for w in sorted(words, key=rank, reverse=True):
        ks, readings = set(w["kanji"]), main_readings(w)
        if rank(w) <= RARE_RANK or w["in_manabi"] or w["expr"] in kept or w["is_marked_common"]:
            continue
        if any(words_left[k] <= 2 for k in ks) or any(readings_left[r] <= 1 for r in readings):
            continue
        dropped.add(w["expr"])
        words_left.subtract(ks)
        readings_left.subtract(readings)
    for by_pos in words_by_pos:
        for pos, ws in by_pos.items():
            by_pos[pos] = [w for w in ws if w["expr"] not in dropped]


def balance_levels(sizes: list[int]) -> list[int]:
    """Each wave's level, from the cards in each wave, so that every level has about as many cards as the rest."""
    per_level = sum(sizes) / NUM_LEVELS
    levels, before = [], 0
    for size in sizes:
        levels.append(int((before + size / 2) / per_level) + 1)
        before += size
    return levels


def compute_component_diff(k: str, twin: str, kanji_info: dict, kiku: dict, kd_all: dict):
    """Compute exact shared vs differentiating components between `k` and `twin`."""
    c_self = kanji_info[k]["components"]
    c_twin = kanji_info[twin]["components"]
    s_self = set(c_self)
    s_twin = set(c_twin)
    shared = [c for c in c_self if c in s_twin]
    only_self = [c for c in c_self if c not in s_twin]
    only_twin = [c for c in c_twin if c not in s_self]

    def fmt(lst):
        out = []
        for g in lst:
            nm = component_label(g, kiku, kd_all)
            out.append({"g": g, "n": nm})
        return out

    note = ATOMIC_DIFF_NOTES.get((k, twin)) or ATOMIC_DIFF_NOTES.get((twin, k)) or ""

    t_info = kanji_info[twin]
    return {
        "k": twin,
        "kw": t_info["keyword"],
        "ms": [m.lower() for m in t_info["accepted_meanings"][:6]],
        "r": t_info["primary_reading"],
        "rs": t_info["accepted_readings"][:6],
        "shared": fmt(shared),
        "selfDiff": fmt(only_self),
        "twinDiff": fmt(only_twin),
        "note": note,
        "strokes": t_info["strokes"],
    }


def main():
    print("1. Loading kanji databases (KANJIDIC2, Jiten, Kiku DB, Kani similar_kanji)...")
    kd_all, kiku, sim_tsv = load_kanji_sources()
    manabi, manabi_kanji = load_manabi()
    jpdb_pair, jpdb_expr, jpdb_kana = load_jpdb_freq()
    jiten_pair, jiten_expr = load_jiten_vocab_freq()
    if not jiten_pair:
        raise SystemExit("data/jiten_freq_global.zip is missing. Run fetch_datasets.py first.")

    joyo = {k for k, v in kd_all.items() if v["grade"] in (1, 2, 3, 4, 5, 6, 8)}
    # Replace non-BMP Joyo variant 𠮟 (U+20B9F) with standard modern Joyo form 叱 (U+53F1)
    if "𠮟" in joyo:
        joyo.discard("𠮟")
        if "叱" in kd_all:
            kd_all["叱"]["grade"] = 8
            joyo.add("叱")
    top_nj = {
        k for k, v in kd_all.items()
        if k not in joyo and v["jiten_rank"] is not None and v["jiten_rank"] <= 1800
    }
    extra_m = {k for k in manabi_kanji if k in kd_all and k not in joyo and k not in top_nj}
    target_kanji = joyo | top_nj | extra_m
    print(f"   Target kanji: {len(target_kanji)} (Joyo={len(joyo)}, top_nj={len(top_nj)}, extra_manabi={len(extra_m)})")

    print("2. Building kanji metadata & visual twin graph...")
    kanji_info = build_kanji_metadata(target_kanji, kd_all, kiku, sim_tsv)

    print("3. Ordering kanji (frequency-first + component prereqs + twin anti-interference)...")
    ordered_kanji, kanji_pos, prereqs = order_kanji_anti_blindness(kanji_info, min_twin_gap=25)

    # Split the kanji into waves. They start afresh every 37 kanji or so, where levels were once cut,
    # as moving them would change the order of published cards.
    total_k = len(ordered_kanji)
    blocks = defaultdict(list)
    for pos, k in enumerate(ordered_kanji):
        kanji_info[k]["pos"] = pos
        blocks[(pos * NUM_LEVELS) // total_k].append(k)
    waves = [ks[i : i + WAVE_SIZE] for ks in blocks.values() for i in range(0, len(ks), WAVE_SIZE)]

    # Compute spacing & prereq metrics
    twin_gaps = []
    for k in ordered_kanji:
        p = kanji_pos[k]
        for t in kanji_info[k]["twins_spacing"]:
            tp = kanji_pos[t]
            if tp > p:
                twin_gaps.append(tp - p)
    twin_gaps.sort()
    prereq_ok = sum(
        1 for k in ordered_kanji for c in prereqs[k] if kanji_pos[c] < kanji_pos[k]
    )
    prereq_total = sum(len(prereqs[k]) for k in ordered_kanji)
    print(f"   Component prereqs satisfied: {prereq_ok}/{prereq_total} (100.0%)")
    print(
        f"   Visual twin pairs checked: {len(twin_gaps)}, "
        f"min_gap={twin_gaps[0] if twin_gaps else 0}, "
        f"p5={twin_gaps[int(len(twin_gaps)*0.05)] if twin_gaps else 0}, "
        f"median={twin_gaps[len(twin_gaps)//2] if twin_gaps else 0}, "
        f">=25: {sum(1 for g in twin_gaps if g >= 25)}/{len(twin_gaps)} ({100*sum(1 for g in twin_gaps if g >= 25)/max(1,len(twin_gaps)):.1f}%)"
    )

    print("4. Parsing JMdict + Manabi + JPDB frequency...")
    vocab_map = parse_jmdict(target_kanji, manabi, jpdb_pair, jpdb_expr, jpdb_kana, jiten_pair)
    print(f"   Clean kanji-only candidate vocab words: {len(vocab_map)}")

    print("5. Selecting kanji-locked i+1 vocabulary words per kanji...")
    selected_by_pos, kanji_word_count = select_vocab_per_kanji(
        ordered_kanji, kanji_pos, kanji_info, vocab_map
    )
    common_by_pos = add_common_words(selected_by_pos, kanji_pos, vocab_map)
    drop_rare_words([selected_by_pos, common_by_pos], kanji_info, jiten_pair, jiten_expr)

    # Two cards for each kanji, and one for each word
    sizes = [
        sum(2 + len(selected_by_pos.get(kanji_pos[k], [])) + len(common_by_pos.get(kanji_pos[k], [])) for k in wave)
        for wave in waves
    ]
    wave_levels = balance_levels(sizes)
    for wave, lvl in zip(waves, wave_levels):
        for k in wave:
            kanji_info[k]["level"] = lvl

    total_vocab = sum(len(v) for by_pos in (selected_by_pos, common_by_pos) for v in by_pos.values())
    covered_kanji = sum(1 for k in ordered_kanji if kanji_word_count[k] > 0)
    manabi_included = sum(
        1 for by_pos in (selected_by_pos, common_by_pos) for vs in by_pos.values() for w in vs if w["in_manabi"]
    )
    print(f"   Selected vocab words: {total_vocab} (Manabi core included: {manabi_included})")
    print(f"   Kanji with >=1 anchor word: {covered_kanji}/{len(ordered_kanji)}")

    # Attach anchor words list (up to 4) + confusable diff objects onto every kanji
    words_by_kanji = defaultdict(list)
    for pos, words in selected_by_pos.items():
        for w in words:
            for ck in w["kanji"]:
                if len(words_by_kanji[ck]) < 5:
                    words_by_kanji[ck].append(
                        {
                            "expr": w["expr"],
                            "rdg": w["primary_reading"],
                            "def": w["main_def"][:70],
                            "lvl": kanji_info[ordered_kanji[pos]]["level"],
                        }
                    )

    # Build final ordered mini-wave curriculum stream!
    # Mini-waves of 4 kanji -> their unlocked vocab words!
    # Guarantee: every vocab word appears STRICTLY AFTER all kanji in that word!
    stream = []
    seen_kanji_stream = set()
    i_plus_one_violations = 0

    for chunk, lvl in zip(waves, wave_levels):
        # 1. Emit kanji in this mini-wave
        for k in chunk:
            info = kanji_info[k]
            twins_payload = [
                compute_component_diff(k, t, kanji_info, kiku, kd_all)
                for t in info["twins_ui"]
            ]
            seen_kanji_stream.add(k)
            stream.append(
                {
                    "kind": "kanji",
                    "level": lvl,
                    "pos": info["pos"],
                    "kanji": k,
                    "keyword": info["keyword"],
                    "accepted_meanings": info["accepted_meanings"],
                    "primary_reading": info["primary_reading"],
                    "accepted_readings": info["accepted_readings"],
                    "display_readings": info["display_readings"],
                    "on_readings": info["on_readings"],
                    "kun_readings": info["kun_readings"],
                    "strokes": info["strokes"],
                    "grade": info["grade"],
                    "is_joyo": info["is_joyo"],
                    "jiten_rank": info["jiten_rank"],
                    "components": info["component_objs"],
                    "confusables": twins_payload,
                    "anchor_words": words_by_kanji.get(k, [])[:4],
                }
            )
        # 2. Emit all vocab unlocked by this mini-wave's kanji
        for k in chunk:
            p = kanji_pos[k]
            for w in selected_by_pos.get(p, []) + common_by_pos.get(p, []):
                if not all(ck in seen_kanji_stream for ck in w["kanji"]):
                    i_plus_one_violations += 1
                stream.append(
                    {
                        "kind": "vocab",
                        "level": lvl,
                        "unlock_kanji": k,
                        "expr": w["expr"],
                        "furigana": w["furigana"],
                        "primary_reading": w["primary_reading"],
                        "accepted_readings": w["readings"],
                        "main_def": w["main_def"],
                        "glossary": w["glossary"],
                        "kanji": w["kanji"],
                        "jpdb_rank": w["jpdb_rank"],
                        "in_manabi": w["in_manabi"],
                        "notes": w.get("manabi_notes", ""),
                    }
                )

    print(f"   Stream items: {len(stream)} (i+1 kanji-lock violations: {i_plus_one_violations})")
    assert i_plus_one_violations == 0, "FATAL: i+1 kanji lock violated!"

    out_path = OUT_DIR / "curriculum.json"
    out_path.write_text(
        json.dumps(
            {
                "stats": {
                    "total_kanji": len(ordered_kanji),
                    "joyo_kanji": len(joyo),
                    "immersion_non_joyo": len(target_kanji) - len(joyo),
                    "total_vocab": total_vocab,
                    "manabi_vocab": manabi_included,
                    "levels": NUM_LEVELS,
                    "kanji_with_twins": sum(1 for k in ordered_kanji if kanji_info[k]["twins_ui"]),
                    "twin_pairs_ge_25_pct": round(
                        100 * sum(1 for g in twin_gaps if g >= 25) / max(1, len(twin_gaps)), 2
                    ),
                    "prereqs_satisfied_pct": round(100 * prereq_ok / max(1, prereq_total), 2),
                },
                "items": stream,
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"\nWrote {out_path} ({out_path.stat().st_size / 1e6:.2f} MB)")

    # Print Level 1 preview + sample twin contrasts
    print("\n=== LEVEL 1 PREVIEW (first 30 stream items) ===")
    for item in stream[:30]:
        if item["kind"] == "kanji":
            tws = ",".join(c["k"] for c in item["confusables"][:3])
            print(
                f"  [L{item['level']:02d} KANJI] {item['kanji']} = {item['keyword']} "
                f"({item['primary_reading']} | acc: {'/'.join(item['accepted_readings'][:4])}) "
                f"twins=[{tws}]"
            )
        else:
            print(
                f"    [L{item['level']:02d} VOCAB] {item['expr']} ({item['primary_reading']}) "
                f"- {item['main_def'][:55]} (jpdb={item['jpdb_rank']}, manabi={item['in_manabi']})"
            )

    print("\n=== SAMPLE TWIN SPACING CHECK ===")
    for group in [("持", "待", "時", "特", "詩", "侍"), ("末", "未"), ("晴", "清", "精", "情", "静", "請"), ("右", "左", "石")]:
        pts = [(k, kanji_pos[k], f"L{kanji_info[k]['level']:02d}") for k in group if k in kanji_pos]
        pts.sort(key=lambda x: x[1])
        print(" ", pts)


if __name__ == "__main__":
    main()
