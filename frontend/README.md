This is a [Next.js](https://nextjs.org) project bootstrapped with [`create-next-app`](https://nextjs.org/docs/app/api-reference/cli/create-next-app).

## Getting Started

First, run the development server:

```bash
npm run dev
# or
yarn dev
# or
pnpm dev
# or
bun dev
```

Open [http://localhost:3000](http://localhost:3000) with your browser to see the result.

## Live developer debug panel

In local development, click **Debug** in the bottom-right corner. The panel shows
recording and playback events, requests in progress, HTTP status and elapsed time,
language-detection labels and scores, and interview state changes. Internal model
stages are not streamed; a pending request does not identify which model is running.

**Copy trace** copies the latest 200 events for troubleshooting; **Clear** resets
them. History lives only in the current tab's memory and resets on refresh. The
trace excludes credentials, session identifiers, audio, transcripts and answer
values. It makes no additional backend or model requests.

The panel is hidden in production builds unless `NEXT_PUBLIC_DEBUG_PANEL=1` is set
at build time. Keep it disabled for patient-facing deployments.

## Short-phrase language detection

At **Choose your language**, hold to talk and say a short phrase. The app first
tries after about 1.2 seconds of active sound, then collects longer samples only
if uncertain. You can release whenever you finish. Every suggestion needs a tap
to confirm; uncertain supported guesses are labelled as possible languages.
Manual language selection is always available.

Capture requires microphone permission and AudioWorklet support on localhost or
HTTPS. It is capped at eight seconds and three serialized CPU detection requests.
The energy gate reduces silence but cannot distinguish all noise from speech.
Two-second synthetic checks passed for all seven languages; real-speaker accuracy
and reliable one-second detection are not established. See the
[implementation and smoke results](../backend/deploy/modal/LANGUAGE_DETECTION.md).

You can start editing the page by modifying `app/page.tsx`. The page auto-updates as you edit the file.

This project uses [`next/font`](https://nextjs.org/docs/app/building-your-application/optimizing/fonts) to automatically optimize and load [Geist](https://vercel.com/font), a new font family for Vercel.

## Learn More

To learn more about Next.js, take a look at the following resources:

- [Next.js Documentation](https://nextjs.org/docs) - learn about Next.js features and API.
- [Learn Next.js](https://nextjs.org/learn) - an interactive Next.js tutorial.

You can check out [the Next.js GitHub repository](https://github.com/vercel/next.js) - your feedback and contributions are welcome!

## Deploy on Vercel

The easiest way to deploy your Next.js app is to use the [Vercel Platform](https://vercel.com/new?utm_medium=default-template&filter=next.js&utm_source=create-next-app&utm_campaign=create-next-app-readme) from the creators of Next.js.

Check out our [Next.js deployment documentation](https://nextjs.org/docs/app/building-your-application/deploying) for more details.
