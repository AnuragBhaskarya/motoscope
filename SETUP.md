# Setting this project up on a new computer

For the agent that was given this project's GitHub link and asked to "set it up". Do all of it yourself, and stop only where this page says the
person is needed. It is written for a MacBook and also works on Linux. The person makes bike videos and may not know programming: tell them
in plain words what is happening, and what you need from them.

## 1. Get the project

The repository is private. If you are not already inside a copy of it:

1. Ask nothing about the place. Use `~/Motoscope`, unless the person named one or that folder is taken.
2. `git clone <link> ~/Motoscope`. On a new Mac, `git` may first open a window that offers Apple's command line tools: the person clicks Install, and
   you try again when it is done.
3. If GitHub refuses, the Mac is not signed in. Install GitHub's tool with `brew install gh` if Homebrew is there, and ask the person to run
   `gh auth login --web` in Terminal and choose GitHub.com, HTTPS, and yes for Git. Never ask for a password or a token.
4. Work inside that folder from now on, and read `CLAUDE.md` there.

## 2. Run setup

```bash
./setup.sh
```

It takes 15 to 40 minutes, mostly downloads (about 3 GB), so run it in the background and keep the computer awake and plugged in. It can be run again at any time;
finished parts are skipped. It installs the programs, both Python environments, the studio's packages, its own browser and the speech and cutout
models. It fetches every clip and picture again from where it first came from, because git holds none. Then it measures the fastest settings for this computer, and tests everything up to a finished video. Results are in `setup/log/summary.txt`.

| Last line | Do this |
|---|---|
| `READY` | go to step 3 |
| `STOPPED: ...` | the person must do that one thing. Give them the exact words or command, then run it again |
| `NOT READY` | read the first `FAIL` and its file in `setup/log/`, fix the cause, and run it again |

Only these need the person: installing Homebrew (it asks for their Mac password), signing in to GitHub, and updating macOS.

## 3. Adapt it to this computer

- **Speed.** `tune` has already chosen the browser's drawing mode and how many pages to draw at once, in `studio/.cache/machine.json`. That file belongs to this computer
  and is not in git. After a big update of macOS, run `./setup.sh tune` with other programs closed.
- **The look.** If the `approved look` check says `LOOK`, open that picture: approved on the left, this computer on the right. Differences nobody would
  see are normal on another graphics chip. If you can see one, it is a bug to fix. Never run `approved ... save` to make the message go away.
- **Something only works on the old computer?** Fix it in the code so that it works on both, add a row to `LESSONS.md`, run `./setup.sh check`, and commit.
  Do not make a separate Mac version.
- **A tool is missing or has changed?** Homebrew may have a newer version than this page knows. What matters is that `./setup.sh check` passes.

## 4. Look at it yourself

The tests cannot see. Do these before you say it is done:

1. Run `node studio/studio.mjs stills stage-demo 3.5 8 9.7 13.6` and look at the four pictures in `videos/stage-demo/review/stills/`: a bike in the dark with its headlight on, then its
   headlight, tank and exhaust standing alone and lit. Text sharp, nothing missing.
2. Run `git status`. Only the tools' `library.db` files may have changed.

## 5. Tell the person

In a few lines: that it is ready, how long a video takes to render here (the `render` check says it), anything marked `warn` and what it means for
them, and what they can do next: give a script and a voiceover for a new video. Also say what is not in the repository: finished videos and voice recordings. To
make `bullet-650-value` again they give you its mp3, and you run `node studio/studio.mjs voice bullet-650-value <file.mp3>` and then `render`.

## Not proven yet

Written on 25 December 2026, on the Linux computer. Check these first, fix them if needed, then remove the line and push.

- **Setup has never run on a real Mac.** The packages and the browser exist for Macs, and the code was checked, but only this run shows it.
- **`setup/media.py` has not been tested.** It fetches every clip and picture again. The `plans`, `approved look` and `render` tests need at least the picture of `stage-demo`.
- **A piece of footage once covered other scenes** in the `approved look` picture (`reveal`, `price` and `duel`), while other tests ran and memory was
  nearly full. The cause is not confirmed. If it happens here, repeat with fewer pages (`tabs` in `studio/.cache/machine.json`) and with `"gl": null`, find which one
  stops it, and make `render` notice such a picture and draw it again. Look through the first finished video for stray pictures.

## Good to know

| | |
|---|---|
| `clip from youtube` warns | YouTube refuses some networks for a while. Everything else works. Try `./setup.sh check` later |
| `clips and pictures` warns | some source is gone or refused. Run `.venv/bin/python setup/media.py` again later. If one is really gone, that old video cannot be made again; new videos are not affected |
| `SKIPPED` in a test | something it needs is not on this computer. The text says what |
| Memory | below 16 GB, close other programs during a render |
| Moving between two computers | `git pull` before working and `git push` after. Two computers must not work on the same video at once: `library.db` cannot be merged |
| The repository must stay **private** | it is the owner's working project, with pictures of other people's bikes and photos in `studio/approved/` |
