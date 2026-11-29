# Free Model Gateway — standalone fact-check workspace

This is a seed for the separate public repository jbmeadows26/free-model-gateway. The source is maintained in Power-Atlas, and each package pins an upstream Git commit and hashes the seven public assets. The only source transformation is the navigation link to Eastern Axis.

## One-time activation
Create the public repository free-model-gateway under jbmeadows26 and enable GitHub Pages with GitHub Actions as its source. Commit the extracted package contents at the repository root. The independent workflow validates tests and exact asset hashes before publishing, then compares the served files byte-for-byte. Intended site: https://jbmeadows26.github.io/free-model-gateway/ (not live until successful verification).

Do not run a second Pages publisher in Power-Atlas: it would replace the full existing website. This repository is exclusively for the independent workspace. No Neon or Supabase dependency, paid hosting, shared inference credentials, or changes to Eastern Axis acceptance are required.

To update, generate a new reviewed upstream package and replace the packaged files together. Never edit the upstream manifest manually to disguise changed content. Actual model access remains user-owned and subject to provider availability and free-tier requirements. The catalog includes user-requested candidates across modalities, local tools and external consumer services. Catalog inclusion is not executable routing or a verified model release/license. The only browser inference adapter remains exact free OpenRouter text models; other modalities and providers require separately verified adapters. The evidence connector is limited to Wikipedia. GitHub Pages is intended for noncommercial public projects, not commercial SaaS hosting. Live inference and browser/provider integration require separate verification.
