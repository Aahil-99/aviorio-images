> Done on Nov 26, 2026: the repo is github.com/Aahil-99/aviorio-images (public), files added, workflow permissions set to read and write. Kept for reference.

# One-time setup (about 10 minutes, you do this once)

The pipeline runs on GitHub's free servers. It reads your product photos from their public
links and saves the finished photos back into the repo, where Shopify can pick them up.
It never needs your Shopify password or any secret.

1. On github.com, click New repository. Name it `aviorio-images`.
   Choose Public (free unlimited runs, and these photos are already public on your store).
   Tick "Add a README". Click Create repository.
2. In the repo, click Add file, then Upload files. Upload `imgtool.py` from this folder.
3. Click Add file, then Create new file. Name it `.github/workflows/images.yml` and paste in the
   contents of `github-repo/.github/workflows/images.yml`. Click Commit changes.
4. Go to Settings, then Actions, then General. Under Workflow permissions choose
   "Read and write permissions" and Save. (This lets the workflow save results to the repo.)
5. In Claude, connect GitHub (Settings, Connectors, GitHub) and give it access to `aviorio-images`.
6. Tell Claude the repo is ready. The first run downloads the free models (a few minutes),
   later runs reuse them.

If you'd rather keep the repo private, it still works for audits and previews, but Shopify can't
fetch photos from a private repo, so applying would need a Shopify token stored as a repo
secret. Public is simpler.
