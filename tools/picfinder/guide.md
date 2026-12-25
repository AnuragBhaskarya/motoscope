# Using picfinder

It finds real pictures of bikes, parts and other things, and can remove the background. Work in this order:

1. **find** one thing. Give `bike` for a whole bike, `bike` and `show` for a part or view, or `query` for
   anything else, such as a helmet or a road.
2. **Look at the image grid.** Choose by picture. Titles can be wrong, so check that it is the right bike and
   generation, that no wheel or mirror is cut off, and that there is no large text or watermark.
3. **Decide how the edit will use it**, then **save** the pick:
   - `no_bg: true` when the subject sits on its own over something else: a bike on a coloured or moving
     background, a spec card, a side-by-side comparison, a part with labels, a thumbnail.
   - Leave it out when the place is part of the point: riding, scenery, a showroom, a dashboard or engine
     close-up that fills the picture, or a full-screen shot with a slow zoom.
   - The same pick can be saved both ways.
   - You choose the `folder`, inside the folder of the video being made. If unsure where a
     relative path starts, give a full one.
4. **Look at the check image.** Pink is transparent. If a part of the bike is missing or something extra was
   kept, **reject** it, which also deletes the file, and save another pick.

In a find result:

- `strong`: a title names the bike and what was asked for. `weak`: no title does, so look harder.
- `bike: unsure`: the text does not confirm the model. Use it only if you can confirm it by eye.
- `official`: from the manufacturer. Prefer these. Many are `transparent` already, so they need no cutting out.
- `variant`: probably a sister model, such as the Tera instead of the Tesi H2. Reject it unless that is wanted.
- `background`: `plain` and `transparent` give the cleanest cutouts. `busy` usually works too.
- `license`: an open license. Credit `creator` if it starts with `by`. Without it, the picture belongs to someone,
  so check the `page` it came from.
- `failed_sources`: websites that did not answer in time. Searching again soon usually includes them.

In a save result:

- `cut_off`: the subject runs out of the picture on those sides, so a cutout has a straight edge there. Put that
  side against the edge of the frame, or choose another picture.
- `pieces`: the cutout has several separate things in it.
- `low_res`: under 700 pixels, so do not show it large.

If nothing fits, use `more`, other words in `also`, or `page` with a link to the manufacturer's page for the bike.
Then report that there is no picture rather than using a similar bike. An error means the search did not finish,
so try again later. AI-made pictures, drawings, toys and watermarked previews are left out when they are marked as
such, but some are not marked. Reject bikes with impossible details or garbled badges.
