# ADArkMode

("ADAM" 😛)

ADArkMode is a vibe-coded, near-black Chrome theme with a neutral-charcoal toolbar and a raspberry-pink active-tab title. It is designed to make the selected tab obvious without adding a colored cast to the rest of Chrome.

Chrome themes are declarative Manifest V3 packages. The installed package has no JavaScript, HTML, permissions, network access, or data collection—only `manifest.json` and a PNG icon. Chrome derives the active tab background from the toolbar color, so a differently colored selected-tab background or outline is not available independently through the theme API. ADArkMode therefore uses pink active-tab text on the same charcoal surface as the toolbar.

## Try it locally

1. Open `chrome://extensions` in desktop Chrome.
2. Turn on **Developer mode**.
3. Select **Load unpacked** and choose this repository's root directory—the
   directory containing `manifest.json`.
4. To remove it, open Chrome Settings > Appearance and select
   **Reset to default**.

After editing the manifest, select **Load unpacked** again (or **Reload** on the
theme's card if Chrome shows one) to apply the changes.

An unpacked copy is local to one Chrome installation. To use it without the
Chrome Web Store, repeat these steps on every computer.

## Validate and package

There is no compilation step. Python is used only by the repository's optional
validation/packaging helper and is not included in the theme ZIP.

```sh
python3 tools/theme.py check
python3 tools/theme.py package
```

The second command creates `dist/adarkmode-<version>.zip`. The ZIP contains
only `manifest.json` and `icons/`, with the manifest at its root.

When making an update:

1. Edit the colors in `manifest.json`.
2. Increase `version` in `manifest.json`.
3. Load and visually test the unpacked theme.
4. Run both commands above and upload the new ZIP.

## Publish as an unlisted Chrome Web Store theme

Unlisted publication is recommended: anyone with the direct Store URL can
install the theme, but it is not searchable. It can be changed to public later.

1. Register in the
   [Chrome Developer Dashboard](https://chrome.google.com/webstore/devconsole/)
   and pay its one-time registration fee (currently US$5; the dashboard is
   authoritative).
2. Run `python3 tools/theme.py package`.
3. In the dashboard, select **Add new item** and upload the ZIP from `dist/`.
4. Copy the fields from [`STORE_LISTING.md`](STORE_LISTING.md). Upload the
   included icon and promotional image, then create the final screenshot by
   following [`store-assets/SCREENSHOT.md`](store-assets/SCREENSHOT.md).
5. In **Privacy practices**, state the single purpose shown in
   `STORE_LISTING.md`, declare that the theme collects no user data, and certify
   the disclosures.
6. In **Distribution**, choose **Unlisted** and the desired regions.
7. Submit for review. Once approved, install it from its direct Store URL.

When signed in to Chrome, Web Store themes are saved to the Google Account and
applied on other signed-in desktop computers. Store publication also provides
automatic updates. Themes are not supported in mobile Chrome.

Official references:

- [Chrome theme format](https://developer.chrome.com/docs/extensions/develop/ui/themes)
- [Prepare an upload ZIP](https://developer.chrome.com/docs/webstore/prepare)
- [Publish an item](https://developer.chrome.com/docs/webstore/publish/)
- [Public, unlisted, and private visibility](https://developer.chrome.com/docs/webstore/cws-dashboard-distribution)
- [Theme syncing](https://support.google.com/chrome_webstore/answer/148695)

Branded Chrome currently ignores command-line `--load-extension` in some
configurations. Use the documented **Load unpacked** button when testing; that
also matches Chrome's supported development workflow.
