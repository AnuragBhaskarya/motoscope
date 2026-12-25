# Using mapmaker

It makes a map file of one country, with the rest of the world around it, for the studio's `CountryMap` template.

1. **make** the country into `videos/<name>/assets/maps`. One map serves the whole video.
2. **Look at the check image.** The country must be whole, and the red ring must be where `start` should be.

- `view` decides whose borders are drawn. Borders are disputed in many places, and some countries require their own version by law.
  For a video about India or for Indian viewers use `ind`. Do not mix views in one video.
- `dots` are spread evenly. They show **an amount, not places**, so the video must say what one dot stands for, and never suggest
  that they show where something happened. Use one dot per 1,000 or per 10,000; between 300 and 1,500 dots look good.
- `start` is where the dots begin to spread, for example a factory. Look the place up, and add its source to `facts.json`.
- Natural Earth is public domain, so no credit is needed on screen.
