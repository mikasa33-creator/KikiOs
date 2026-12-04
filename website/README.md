# KikiOS Official Website

Static, responsive project website using the KikiOS Tiger Shark Cyan identity.

## Preview locally

Open `index.html` in a browser, or run a local static server from this directory:

```bash
python3 -m http.server 8080
```

Then visit `http://localhost:8080`.

## Sponsor / advertising slot

The page currently includes a clearly labelled sponsor placement. It is a **placeholder**, not a live advertisement and does not collect visitor data.

Only add an advertising network's official code after:
1. The site has a public, stable URL and meets that network's publisher policies.
2. The publisher account and site are approved.
3. The account holder meets the network's age and payment requirements. For Google AdSense, publishers must be 18 or older; a parent or guardian can apply and manage the account for a younger site owner.
4. A privacy policy and any required consent disclosures are published before ad tracking is enabled.

Do not paste arbitrary third-party scripts into the site. Keep ads limited and clearly separated from download/navigation controls.

## Deployment

The repository includes a GitHub Pages workflow at `.github/workflows/deploy-website.yml`. Enable GitHub Pages in repository Settings and select **GitHub Actions** as the build and deployment source. The workflow publishes only the `website/` directory.

The repository is currently private. Confirm the account's GitHub plan and Pages visibility rules before expecting a public Pages URL. The ISO build workflow is separate and unchanged.