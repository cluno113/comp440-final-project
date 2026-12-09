# web/

`prototype.html` is the web prototype: a pixel-style game where you build your favorite sandwich from the Cheese Shop line (only the bread is required; protein, cheese, condiments and produce are optional), rate each ingredient 0–10, shape the flavor on a radar chart, and get a surprise sandwich from Claude next to the closest menu sandwich. It also has a gallery with likes and a taste profile that carries over between rounds.

Published version: https://claude.ai/artifact/4k9Fh1BTCBfjpCyoC3uzVs (Claude and saved progress only work there). Opened straight from this folder in a browser, it still runs, with a no-AI surprise sandwich and saving in the browser.

The ingredient and menu data are copied into the page from `data/ingredients_claude.csv` and `data/cheese_shop_menu.csv`. If those change, update the page too.
