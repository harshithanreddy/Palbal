"""Regression tests for the cross-checks against palworld.gg (read 2026-12-05) and against the dataset's own spawn data."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from palaudit.breeding import audit_combos
from palaudit.clean import analysis_frame, build_pal_frame, load_dataset
from palaudit.explorer import Explorer, starter_pool

DATA = load_dataset()
DF = build_pal_frame(DATA)
AUD = analysis_frame(DF).reset_index(drop=True)

# name, breeding rank, rarity: as listed on https://palworld.gg/breeding-calculator
PALWORLD_GG = """Aegidron 30 8|Amione 2520 2|Anubis 480 10|Arsox 2320 4|Astegon 490 9|Azurmane 420 7|Azurobe 1830 7|Bakemi 1540 4|Bastigor 50 8|Bellanoir 620 20|Bellanoir Libero 130 20|Blazamut 410 9|Blazamut Ryu 100 10|Bushi Noct 840 7|Cattiva 2760 1|Chikipi 3080 1|Croajiro Noct 1860 5|Dandilord 60 8|Digtoise 1550 5|Dynamoff 1400 6|Fenglope 1960 3|Fenglope Lux 900 3|Frostallion 150 20|Frostallion Noct 110 20|Gloopie Primo 1630 6|Hartalis 90 10|Jetragon 70 20|Lamball 3050 1|Menasting Terra 640 10|Necromus 190 20|Neptilius 160 20|Paladius 180 20|Prixter Lux 850 6|Shaolong 40 9|Shadowbeak 550 10|Silvance 80 8|Skutlass Ignis 1590 5|Slowatt 1750 4|Snock 1780 2|Snock Terra 1500 3|Souffline 2000 3|Teafant 3070 1|Univolt Cryst 540 6|Venusa 970 5|Vixy 3060 2|Warsect 1280 8|Warsect Terra 630 9|Wistella 1180 2|Xenogard 990 9|Xenolord 400 8|Xenovader 1820 7|Elgrove 2020 6|Mimog 1740 7|Relaxaurus Lux 770 9|Jormuntide Ignis 170 9|Lyleen Noct 220 10|Knocklem Ignis 210 10|Needoll Noct 1580 3|Selyne 360 9|Faleris 500 9|Faleris Aqua 450 9"""


class TestPalworldGG(unittest.TestCase):
    def test_rank_and_rarity_match_for_sampled_pals(self):
        by = AUD.set_index("name")
        rows = [x.rsplit(" ", 2) for x in PALWORLD_GG.split("|")]
        self.assertEqual(len(rows), 61)
        for n, rank, rar in rows:
            self.assertIn(n, by.index, n)
            self.assertEqual((int(by.loc[n, "rank"]), int(by.loc[n, "rarity"])), (int(rank), int(rar)), n)

    def test_name_correction_applied_and_raw_kept(self):
        self.assertIn("Snock Terra", set(AUD["name"]))
        self.assertNotIn("Snock Lux", set(AUD["name"]))
        self.assertEqual(AUD.set_index("name").loc["Snock Terra", "raw_name"], "Snock Lux")
        self.assertEqual(AUD["name"].nunique(), 288)

    def test_variant_name_suffixes_agree_with_codes_except_known_game_quirks(self):
        suffix = {"Ground": "Terra", "Electric": "Lux", "Thunder": "Lux", "Fire": "Ignis", "Ice": "Cryst", "Dark": "Noct",
                  "Water": "Aqua", "Grass": "Botan", "Neutral": "Primo", "Gold": "Gild", "Dragon": "Ryu"}
        bad = [r["name"] for _, r in AUD.iterrows()
               if r["code"].split("_")[-1] in suffix and "_" in r["code"]
               and not r["name"].endswith(" " + suffix[r["code"].split("_")[-1]])]
        # Dazzi Noct and Bellanoir Libero are the game's own names (palworld.gg agrees), not errors
        self.assertEqual(sorted(bad), ["Bellanoir Libero", "Dazzi Noct"])


# name|deck|rarity|work suitability|elements, as listed on https://palworld.gg/pals (read 2026-12-05).
# palworld.gg calls Lumbering "Deforesting"; it is written here with the dataset's name.
PALWORLD_GG_LIST = """Aegidron|184|8|Mining 8|Dragon,Earth
Amione|47|2|Watering 1,Handiwork 2,Transporting 1|Water
Anubis|139|10|Handiwork 6,Mining 6,Transporting 4|Earth
Arsox|58|4|Kindling 3,Lumbering 2|Fire
Astegon|158|9|Handiwork 3,Mining 7|Dragon,Dark
Beegarde|67|4|Planting 2,Handiwork 2,Gathering 3,Lumbering 2,Medicine Production 2,Transporting 2,Farming 3|Leaf
Bellanoir|195|20|Handiwork 5,Medicine Production 5,Transporting 4|Dark
Bellanoir Libero|195B|20|Handiwork 6,Medicine Production 7,Transporting 4|Dark
Dandilord|194|8|Planting 8,Handiwork 6,Gathering 5,Medicine Production 6,Transporting 3|Leaf,Dark
Dynamoff|172|6|Generating Electricity 6,Gathering 3,Transporting 3|Electricity
Elizabee|68|8|Planting 4,Handiwork 4,Gathering 4,Lumbering 3,Medicine Production 4|Leaf
Frostallion|200|20|Cooling 7|Ice
Frostallion Noct|200B|20|Gathering 7|Dark
Hartalis|197|10|Gathering 7,Lumbering 7|Normal
Jetragon|202|20|Gathering 8|Dragon
Knocklem Ignis|159B|10|Kindling 5,Mining 7,Transporting 7|Fire
Lapure|170|4|Handiwork 6,Gathering 5|Normal
Lyleen Noct|186B|10|Handiwork 5,Gathering 6,Medicine Production 7|Dark
Mimog|144|7|Gathering 1,Transporting 2|Normal
Muffly|59|2|Cooling 2,Transporting 1|Ice
Necromus|199|20|Lumbering 6,Mining 6|Dark
Ophydia|175|9|Watering 5,Planting 7|Leaf,Water
Orserk|187|9|Generating Electricity 8,Handiwork 3,Transporting 4|Dragon,Electricity
Pupperai|13|2|Gathering 1,Lumbering 1,Transporting 1|Earth
Renjishi|183|7|Kindling 8,Handiwork 6,Gathering 5,Transporting 5|Fire
Shaolong|192|9|Watering 8,Gathering 5|Dragon,Water
Silvance|193|8|Planting 6,Handiwork 6,Gathering 4,Medicine Production 8,Transporting 2|Leaf
Snock|163|2|Generating Electricity 4|Electricity
Snock Terra|163B|3|Generating Electricity 4|Electricity,Earth
Solenne|182|7|Handiwork 8,Gathering 4,Transporting 2|Dark,Normal
Wistella|181|2|Handiwork 6,Medicine Production 6,Transporting 1|Dark
Xenogard|146|9|Mining 4|Dragon
Xenolord|196|8|Gathering 2|Dark,Dragon
Eidrolon|171|7|Transporting 6|Dragon,Dark
Lamball|1|1|Handiwork 1,Transporting 1,Farming 1|Normal
Cattiva|2|1|Handiwork 1,Gathering 1,Mining 1,Transporting 1|Normal
Chikipi|3|1|Gathering 1,Farming 1|Normal
Sparkit|42|1|Generating Electricity 1,Handiwork 1,Transporting 1,Farming 1|Electricity
Penking Lux|18B|7|Watering 2,Generating Electricity 3,Handiwork 2,Mining 3,Transporting 3|Water,Electricity
Foxparks Cryst|29B|1|Cooling 2|Ice
Mossanda Lux|102B|7|Generating Electricity 4,Handiwork 3,Lumbering 4,Transporting 4|Electricity
Venusa|178|5|Handiwork 6,Gathering 6,Medicine Production 5,Transporting 2|Dark
Fenglope Lux|83B|3|Generating Electricity 5,Lumbering 4|Electricity
Dupin|176|7|Kindling 7,Handiwork 5,Medicine Production 4,Transporting 2|Fire
Jormuntide|121|8|Watering 7|Dragon,Water
Whalaska|151|8|Watering 5,Cooling 6|Ice,Water
Verdash|152|8|Planting 4,Handiwork 5,Gathering 5,Lumbering 3,Transporting 3|Leaf
Wumpo|134|7|Handiwork 3,Lumbering 5,Cooling 5,Transporting 6|Ice
Tanzee|23|1|Planting 1,Handiwork 1,Gathering 1,Lumbering 1,Transporting 1|Leaf
Panthalus|203|10||Water
Astralym|204|10||"""


class TestPalworldGGList(unittest.TestCase):
    def test_deck_rarity_work_and_elements_match_for_51_pals(self):
        by = AUD.set_index("name")
        work_cols = [c for c in AUD.columns if c.startswith("work_")]
        lines = PALWORLD_GG_LIST.strip().splitlines()
        self.assertEqual(len(lines), 51)
        for line in lines:
            name, deck, rar, work, el = line.split("|")
            r = by.loc[name]
            exp_work = {w.rsplit(" ", 1)[0].lower().replace(" ", "_"): int(w.rsplit(" ", 1)[1]) for w in work.split(",") if w}
            got_work = {c[5:]: int(r[c]) for c in work_cols if r[c] > 0}
            got_el = sorted(e for e in (r["element1"], r["element2"]) if isinstance(e, str) and e != "None")
            self.assertEqual(str(r["deck"]).lstrip("0"), deck, name)
            self.assertEqual(int(r["rarity"]), int(rar), name)
            self.assertEqual(got_work, exp_work, name)
            self.assertEqual(got_el, sorted(e for e in el.split(",") if e), name)


class TestAttackIsShotAttack(unittest.TestCase):
    def test_dataset_attack_equals_shot_attack_not_melee(self):
        import pandas as pd
        m = pd.read_csv(Path(__file__).resolve().parents[1] / "data" / "external" / "melee_spotcheck.csv")
        by = AUD.set_index("name")
        for _, r in m.iterrows():
            self.assertEqual(int(by.loc[r["name"], "attack"]), int(r["shot_attack"]), r["name"])

    def test_melee_differs_from_shot_for_most_checked_pals(self):
        import pandas as pd
        m = pd.read_csv(Path(__file__).resolve().parents[1] / "data" / "external" / "melee_spotcheck.csv")
        self.assertEqual(int((m["melee_attack"] != m["shot_attack"]).sum()), 6)
        self.assertEqual(len(m), 7)


class TestWildAvailability(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(int(AUD["has_spawns"].sum()), 280)
        children = {c for _, _, c in audit_combos(DATA, DF)}
        with_spawn = AUD[AUD["code"].isin(children)]["has_spawns"]
        self.assertEqual((len(with_spawn), int(with_spawn.sum())), (81, 80))

    def test_no_spawn_pals_are_exactly_these_and_none_can_be_bred_from_starters(self):
        no = AUD[~AUD["has_spawns"]]
        self.assertEqual(sorted(no["name"]), sorted(["Xenogard", "Bellanoir", "Xenolord", "Bellanoir Libero",
                                                     "Blazamut Ryu", "Hartalis", "Panthalus", "Astralym"]))
        ex = Explorer(DATA, AUD)
        depth = ex.depth(ex._owned(starter_pool(AUD, 2)))
        for n in no["name"]:
            self.assertEqual(depth[ex.idx(n)], -1, n)

    def test_wild_info(self):
        ex = Explorer(DATA, AUD)
        w = ex.wild_info("Fenglope Lux")
        self.assertEqual((w["min_level"], w["max_level"]), (57, 80))
        self.assertIsNone(ex.wild_info("Astralym"))
        self.assertLessEqual(ex.wild_info("Lamball")["min_level"], 3)


if __name__ == "__main__":
    unittest.main()
