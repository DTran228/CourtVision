# Private iPhone acceptance

This is an operator/device QA checklist, not a required end-user review flow.
The current upload/history destination is **View analysis**. Check loading,
automatic candidate playback/seek, error/retry and the explicit unavailable final
statistics state first. Editing below is an optional regression check only;
the old FG% wording is now **reviewed shot success**, not official game FG%.
See [automatic analysis status](AUTOMATIC_ANALYSIS.md) for the accuracy gate.

Use isolated staging data, not your normal practice history. Keep the computer
and iPhone on the same trusted Wi-Fi. API, worker and Expo must all stay running.

## Open the project

1. Open Expo Go on iPhone and allow Local Network access when requested.
2. On the computer, run `npx expo whoami` from mobile/ to identify the Expo
   account. Sign into that same account in Expo Go (account/avatar icon).
   [Expo requires matching CLI and Expo Go logins on physical iOS devices](https://expo.dev/changelog/expo-go-57-login).
   Enter credentials only in Expo's own login flow.
3. Scan the Expo project QR using the iPhone Camera app and choose Open in Expo
   Go. Wait for CourtVision to load. If Expo reports an incompatible SDK, record
   the complete message and installed Expo Go version; do not assume an export
   proves that the installed native client supports this project.
4. In CourtVision Home, enter the computer's Wi-Fi API URL including `:8000`.
   Enter the separately supplied staging backend token and tap
   **Connect / refresh history**. A new staging database has empty history.

The Expo login permits opening the project in Expo Go. The backend token permits
access to CourtVision's jobs, reviews and videos. Keep tokens out of chat,
screenshots, Git and Paperclip evidence. During the coordinating session, the
temporary connection details and QR are under the ignored
`data/phone-staging-2026-11-27/` directory.

## Check the real workflow

Record device model, iOS/Expo Go version, source revision/file hashes, and each
result. Record errors without credentials. A human report is device evidence;
backend logs alone cannot prove that a video played correctly.

1. **Connect and reject a wrong token.** A wrong token should show a 401 error;
   restore the correct token and refresh successfully.
2. **Choose and upload.** Tap Get started, choose a disposable supported video
   (CFR, zero timeline, at most 120 seconds / 250 MiB / 1080p), grant Photos
   access, and tap Upload and analyze on computer. Canceling the picker should
   leave the prior selection intact. Record upload errors rather than retrying
   indefinitely. An iPhone recording may be VFR and require a CFR export.
3. **Wait and reopen.** Observe queued/running/progress, return Home, reopen the
   job, and wait for success or an actionable failure. Record the actual wait;
   the synthetic backend checks do not establish expected phone latency.
4. **Play and seek.** Open Review results, play the original, tap a candidate and
   verify playback seeks near its timestamp. Check that the token-protected
   video, not just JSON results, is accessible on iPhone.
5. **Correct and save.** Change an outcome and timestamp, add/remove a disposable
   attempt, save, leave, and reopen. Verify the saved values/revision. During a
   save or reload, correction controls should be disabled until it completes.
6. **Confirm completeness.** Unknown outcomes or an incomplete review should not
   show a definitive FG%. Watch the full clip, resolve outcomes and confirm All
   attempts reviewed before saving. An empty session has no FG%.
7. **Recovery.** With the coordinator, test an API restart and a disposable
   interrupted-worker/retry case. Confirm saved review/media still open.

After any relevant code or dependency change, reload the final candidate and
repeat affected phone checks. These steps do not constitute a signed iPhone app
build or production deployment. Expo Go/Metro availability and Expo login remain
dependencies of this source-run setup; a separately installed client requires
its own build and distribution qualification.
