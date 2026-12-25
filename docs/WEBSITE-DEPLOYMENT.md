# Website deployment

The website is built from `website/` and deployed with
`.github/workflows/deploy-website.yml`.

## One-time GitHub Pages setup

The repository must have GitHub Pages enabled before the workflow can deploy.
A repository administrator can configure it in GitHub:

1. Open the KikiOS repository and go to **Settings**.
2. Open **Pages** under **Code, planning, and automation**.
3. Under **Build and deployment**, set **Source** to **GitHub Actions**.
4. Save the setting.

The deploy workflow checks whether the Pages site exists before calling
`actions/configure-pages`. If Pages is not enabled, it leaves the workflow
green with a warning and skips the artifact upload and deploy jobs. After the
one-time setup, run **Deploy KikiOS Website** from the Actions tab or push a
change under `website/`.

No personal access token is needed for normal deployment after Pages is
enabled; the workflow uses its scoped `GITHUB_TOKEN` permissions.

GitHub's official instructions:
https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site
