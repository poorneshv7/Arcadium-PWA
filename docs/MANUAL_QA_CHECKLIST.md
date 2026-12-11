# Manual functional and accessibility QA checklist

Use this checklist against the running application in a test profile or a backed-up
database. Record the tester, date and actual result only after performing each check.
The **Actual result** cells are intentionally blank; automated tests do not count as
manual results.

| ID | Area | Check | Expected result | Actual result |
|---|---|---|---|---|
| F01 | Upgrade and records | Back up an existing database, start the upgraded app, then compare catalogue, friend and session records with the backup. | The app opens; existing records remain; a pre-existing Wishlist state appears in the separate wishlist flag and Backlog; ownership and installation are not guessed. | |
| F02 | Game editing | Edit title, platform, genre, developer, publisher, release year, description, progress, rating, playtime, favourite, ownership, installation and wishlist, then save. | Each valid field persists; installation is labelled as manually recorded; unrelated personal fields remain unchanged. | |
| F03 | Game form validation | Submit missing, out-of-range and malformed values, including an invalid year, rating, playtime and library state. | The form identifies invalid fields; the record is not silently reset or partially updated. | |
| F04 | Separate library states | Change ownership, installation and wishlist independently, then use each library filter. | Changing one state does not overwrite the others; counts and filtered results agree with the saved states. | |
| F05 | Dashboard links | Open each dashboard statistic card and action. | Each card links to the matching library, achievement, leaderboard or statistics view. | |
| F06 | Game artwork and links | Open each game by clicking its library card; inspect artwork, official game links and available Steam store/demo links. | Each game page opens without a server or offline error; artwork loads locally; links identify the intended game and open safely; missing integrations are not shown as verified. | |
| F07 | Achievements | View a game with Steam data and one with no Steam data; try to find a manual add/unlock action. | Steam-derived non-demo records are clearly identified; sample definitions are labelled unverified and are not shown as earned; no manual achievement creation or unlock control is available. | |
| F08 | Steam integration | With a test SteamID64 and server API key, sync a public profile/game; repeat with the key absent or profile private. | Successful sync uses Steam data; unavailable or private data gives clear feedback and does not fabricate achievements or activity. | |
| F09 | Achievement activity | Compare the homepage activity, achievements page and individual game pages after sync. | Only verified unlock activity appears as earned; game artwork and game grouping are correct; sample definitions remain separate. | |
| F10 | Friends and leaderboard | Review seeded friend profiles, edit a local friend, add a friend, and compare equal achievement totals. | Fictional samples are labelled; manually entered friend data is distinguished from live information; equal totals share a competition rank. | |
| F11 | Statistics | Mark a game owned and record playtime; compare the pie chart, weekly chart and most-played list. | The pie includes owned games only; percentages total 100%; weekly activity includes only logged sessions and labels its period. | |
| F12 | Media | Upload supported image and video files, view them, delete them, then try unsupported and over-limit files. | Supported files work; invalid files are rejected with feedback; uploads remain local and can be removed. | |
| F13 | Data export | Download and inspect a JSON backup. | Database records and local settings are included; the server API key and uploaded file contents are excluded; the download is not cached. | |
| F14 | Offline behaviour | Load the app online, disconnect, open a page and attempt a write action; then reconnect. | Navigation shows the offline fallback with clear guidance; live pages/forms, media and downloads are not served from the service-worker cache; writes work again after reconnecting. | |
| F15 | Responsive navigation | Test the primary navigation at desktop width and mobile widths, including the More menu. | Destinations remain reachable without horizontal overflow; More opens/closes by keyboard and pointer; Escape closes it and focus returns to its trigger. | |
| F16 | Interface layout | Choose Automatic, Desktop and Mobile in Settings, save each choice, then revisit Settings and resize the viewport. | The selected choice persists; Automatic responds to viewport width; Desktop and Mobile use their respective responsive navigation modes without horizontal overflow. | |
| A01 | Keyboard | Starting at page load, use Tab, Shift+Tab, Enter, Space and Escape through navigation, filters, dialogs and forms. | Every interactive control is reachable and operable in a logical order; no keyboard trap occurs. | |
| A02 | Focus visibility | Navigate all pages without a pointer. | The focused link, button, input, menu item and dialog control have a clearly visible focus indicator. | |
| A03 | Names and structure | Inspect with a screen reader or accessibility tree. | Controls have useful accessible names; decorative icons are hidden from assistive technology; headings, landmarks, labels, errors and chart descriptions are understandable. | |
| A04 | Contrast and themes | Test dark, light and system themes, including high-contrast mode. | Text, controls, focus indicators, icons, chart labels and error states remain distinguishable and readable. | |
| A05 | Zoom and text scale | Test browser zoom to 200% and each application text-size option. | Text remains readable; content reflows without loss, clipping or two-dimensional scrolling for ordinary page content. | |
| A06 | Motion | Enable the application reduced-motion preference and the operating-system reduced-motion setting. | Non-essential transitions and smooth scrolling are reduced or removed. | |
| A07 | Touch and small screens | Test at 320 px, 375 px and tablet widths using touch or device emulation. | No essential content or controls are clipped; touch targets are usable; tables and charts remain understandable. | |
| A08 | Validation feedback | Submit a form with invalid data using keyboard navigation and a screen reader. | Errors are associated with fields, announced or discoverable, and do not rely on colour alone. | |
