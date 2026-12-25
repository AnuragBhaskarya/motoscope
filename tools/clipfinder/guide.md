# Using clipfinder

It finds 2-5 second clips without talking heads. Work in this order:

1. **find** one visible thing. For a part or feature, give `bike` and `show`, plus other wordings in
   `also` (include Hindi words for Indian bikes). For general footage, use `broll` instead of `show`.
2. **Look at the image grid.** Choose by picture. Ratings only tell what was *said* nearby, and frames
   can show something else or the wrong bike.
3. **cut** the pick: `3fa9c1:2` is result 2, `3fa9c1:2.3` is its third frame. You choose the `folder`, inside the
   folder of the video being made. If unsure where a relative path starts, give a full one.
4. **Look at the check image**, then **approve** or **reject** the clip id. Reject anything that does not
   clearly show what was asked for. Rejecting also deletes the file.

Status of a find:

- `strong`: the words were said in a video about this bike.
- `weak`: partial match, or the title does not confirm the bike.
- `broll`: good-looking footage. The kind of shot is not checked, and a video about
  several bikes can show another one.
- `substitute`: shows the `similar` bike. Never present it as the requested one.
- `none`: nothing found. Try other words.

**When nothing in the grid fits**, whatever its rating, never cut the closest wrong one. You know the
script, so you decide, in this order:

1. Try `more`, other words in `also`, or **preview** a whole video.
2. Use general footage of the same bike, if the line still makes sense over it. When a result is not
   `strong` it includes `fallback`, the input for that **find**. If the line points at a specific part
   ("look at this exhaust"), general footage may mislead, so skip to step 3.
3. Report that there is no clip for this line, so the script or visual can change.

An error is not the same as `none`: the search did not finish, so try it again later.

If cut refuses a clip, use one of the times in `try_instead`.
Not detected: logos, on-screen text, people from behind, and the exact model year.
Pass the same `project` name for one video, so it does not get the same moment twice.
**get** downloads a saved clip again by id. If it says `gone`, use `find_again` as the input for **find**. Use **clean** on a video's folder when its edit is finished.
Run at most two tools at once.
