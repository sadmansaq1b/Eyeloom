# Eyeloom

A map of 41 visual techniques, woven from your own image library.
Pick a technique, see who uses it, combine up to three, and turn them into a campaign brief.
For Windows. Everything stays on your PC.

![The full map: six groups of techniques with images around them](docs/map.webp)

Good designers know why an image works. Eyeloom gives that "why" a name: colour pop, missing piece,
light in the dark, shape rhyme. Every technique says what it is, how to use it, how to move it, and what goes wrong.

![Two techniques combined, with the image that uses both in front](docs/technique.webp)

## Install

**Easiest:** download `Eyeloom-windows.zip` from the [latest release](https://github.com/sadmansaq1b/Eyeloom/releases/latest),
unzip it somewhere permanent and open `Eyeloom.exe`. You do not need Python.
The app is not code-signed, so Windows may show a blue "Windows protected your PC" message the first time.
Choose **More info**, then **Run anyway**, if you trust this repo. You can also use the Python version below.

**With Python 3.10+:** download the source, unzip it somewhere permanent and double-click `install.bat`.
It installs two libraries and puts Eyeloom on your Desktop and in the Start menu. `uninstall.bat` removes the shortcuts.

The window uses Microsoft Edge WebView2, which most Windows 10 and 11 PCs already have. Without it, Eyeloom opens in your browser.

## Use it

- **Explore:** click a technique or an image. Hold Shift and click to combine up to three techniques.
- **Add your own images:** drop an image or a video on the window. For a video, pause on the frame you want.
  Choose 1 to 4 techniques, strongest first, and write one sentence on why it works.
- **Find your habits:** choose **My work**. High numbers are techniques you lean on. Low numbers are worth trying.
- **Write a campaign brief:** press the blue button, fill in what you know and copy the result into any AI chat,
  or send it to a designer. Rules you always follow are remembered.
- **Study others honestly:** mark other people's work as "to study". Learn the technique, never copy the picture.

Keys: `/` searches, `Esc` returns to the full map.

## Your library

Eyeloom starts with 33 sample images, drawn for this project. Remove them any time from the bottom of the side panel.

Your images live in `Documents\Eyeloom`: a readable `library.json` and an `images` folder. To move it, copy the folder
and choose **Use another folder**. Images you remove go to a `removed` folder inside the library, so nothing is lost by accident.

Eyeloom keeps resized copies (up to 1600 px). It never changes or moves your originals.

## Privacy

There are no accounts, no tracking and no uploads. The window talks to a small server inside the app that only your own PC can reach.

## Develop

```
pip install -r requirements.txt
python eyeloom.py                 # open the app
python eyeloom.py --serve 4190    # no window, for a browser
python tools/test_app.py          # tests, with a temporary library

npm install && npm run build      # after changing src/app.ts
python tools/make_samples.py      # redraw the sample images (needs Chrome or Edge)
tools\build_exe.bat               # build the exe (needs pyinstaller)
```

Techniques are in `ui/taxonomy.json`. Suggestions for clearer wording or a missing technique are welcome in Issues.

## Licence

[MIT](LICENSE). Fonts and libraries are credited in [NOTICE.md](NOTICE.md).
