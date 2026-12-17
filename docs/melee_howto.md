# Getting Melee Attack for every Pal

The dataset only has Shot Attack. To test how much that matters, you need a CSV with Melee Attack for all 288 Pals.

## What the file must look like

Save it as `data/external/melee_attack.csv`. Required columns: `name,melee_attack`. Strongly recommended: also `deck,hp,shot_attack,defense`. Those extra columns are compared with the dataset, which catches a shifted column or a wrong row before any analysis runs. Rows for the Tides of Terraria creatures are fine; they are ignored.

```
name,deck,hp,melee_attack,shot_attack,defense
Lamball,001,70,70,70,70
...
```

## Option A: collect it in your browser (about 3 minutes)

palworld.gg shows Melee Attack and Shot Attack on each Pal's page. This script visits each Pal page from the list, one request every quarter of a second, and downloads a CSV. It is equivalent to browsing 299 pages slowly; check the site's terms if you are unsure.

1. Open https://palworld.gg/pals in Chrome and wait for the list to load.
2. Press F12, open the **Console** tab. If Chrome blocks pasting, type `allow pasting` and press Enter first.
3. Paste this and press Enter:

```js
(async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const links = [...new Set([...document.querySelectorAll('a[href^="/pal/"]')].map(a => a.getAttribute('href')))];
  console.log(links.length + ' Pal pages found');
  const rows = [['name', 'deck', 'hp', 'melee_attack', 'shot_attack', 'defense']];
  const failed = [];
  for (const [i, href] of links.entries()) {
    try {
      const html = await (await fetch(href)).text();
      const doc = new DOMParser().parseFromString(html, 'text/html');
      const text = doc.body.textContent.replace(/\s+/g, ' ');
      const name = (doc.querySelector('h1')?.textContent || '').trim();
      const deck = (text.match(/No\.\s*(\d+B?)(?![a-z])/) || [])[1] || '';  // the (?![a-z]) stops a name's first letter, e.g. 'B' in Beakon, being read as a variant suffix
      const m = text.match(/HP\s*(\d+)\s*Melee Attack\s*(-?\d+)\s*Shot Attack\s*(-?\d+)\s*Defense\s*(-?\d+)/);
      if (!m) { failed.push(href); continue; }
      rows.push(['"' + name + '"', deck, m[1], m[2], m[3], m[4]]);
    } catch (e) { failed.push(href); }
    if (i % 25 === 0) console.log(i + ' / ' + links.length);
    await sleep(250);
  }
  const blob = new Blob([rows.map(r => r.join(',')).join('\n')], { type: 'text/csv' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob); a.download = 'palworld_gg_stats.csv'; a.click();
  console.log('done: ' + (rows.length - 1) + ' rows. failed:', failed);
})();
```

4. When it finishes, a file `palworld_gg_stats.csv` downloads. Move it to `data/external/melee_attack.csv`.
5. Run:

```powershell
python scripts/melee_sensitivity.py
```

If the script prints "0 Pal pages found" or lists many failures, the page layout differs from what it expects; copy the console output and send it back.

## Option B: fill it in by hand

Open each Pal's page on palworld.gg and type the values. Only the 288 audit Pals are needed. The `melee_attack` column is the one that matters; fill the others too if you can.

## What the check does

`scripts/melee_sensitivity.py` first validates the file (every audit Pal present, no duplicates, no negative values, HP, shot attack and defence equal to the dataset). If anything is wrong it prints what and stops without analysing. Otherwise it writes `docs/melee_sensitivity.md` covering:

- how melee and shot attack relate;
- dominance with melee counted as a fourth combat stat (which of the 33 survive);
- tuning residuals under four definitions of power, including what happens to Gloopie Primo and Dynamoff;
- the element results under each definition.
