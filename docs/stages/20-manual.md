# Stage 20 manual guide — Responsive layouts and reusable widgets

## Setup

Use Windows x64 and the repository virtual environment. From the repository root:

```powershell
$trial = Join-Path $PWD ('build/stage20-manual-' + [guid]::NewGuid())
./.venv/Scripts/python.exe -m tools.stage16_fixture $trial
./.venv/Scripts/python.exe -m loreengine.editor
```

Open the printed project manifest or select it in **Project → Project Catalog…** if it is already registered. The fixture supplies PNG artwork. For a font check, import a TTF or OTF you have permission to use. An export is optional for this stage. Use the [Windows prerequisites](09-manual.md#setup) and the printed export destination.

## M20-01

1. In **Project → Game Presentation…**, enable the opening and create an editable **Opening Layout**. Turn on **Use responsive canvas and anchors**. Add an Image and select an imported fixture PNG. Use **Edit** to set the image anchor to Right and set the Continue button anchor to Left. Switch among 4:3, 16:9, and 21:9. Expect edge alignment and an undistorted image. The aspect presets are placement previews. Use **Editing canvas** to drag root widgets and **Edit** to position anchored and nested widgets.
2. In **Menu Layout**, create an editable layout and enable the responsive canvas. Add a Container and set **Child layout** to Column and **Padding** to 0.05. Place it in an unused area or move and resize the starter buttons to make room. Add a Slider, Progress, Dropdown, Toggle, Key Capture, and List. Set each control's parent to the container. Give the slider and progress bar the same value channel, such as `level`. Add several choices to the dropdown and at least 20 rows to the list. Expect the controls to line up within the container padding.
3. Select a styled widget and choose **Save Selected Appearance as Style…**. Set another widget's **Appearance style** to the same name. If testing fonts, select a main font and add another through **Fallback Fonts…**. Click **OK**, save, and reopen to verify that the hierarchy, assets, styles, and widget values persisted.
4. Choose **Play → Play Story**. Continue into the main menu. Tab between controls. Drag the slider and then use Left and Right. Expect the progress bar to follow both. Open the dropdown with the mouse and select an item. With the dropdown focused, use Left and Right to select another item. Toggle with Enter or a click. Activate key capture and press R, then repeat and cancel with Escape. Expect the accepted key to stay visible. Scroll the list with the wheel or Page Down while it is focused. Expect its rows to stay within the widget.
5. Switch to windowed mode through the existing **Settings → Display** if needed. Return to the authored menu, set a widget value, then resize the window. Expect widgets to reposition, with the active control, values, and scroll position retained. Use New Game and Quit to confirm normal navigation. Screen-local control values reset when you leave and reopen that screen. Stage 21 connects authored widgets to persistent game settings.

Record the observed result in [MANUAL_TESTS.md](../../MANUAL_TESTS.md).
