#!/usr/bin/env bash
# Runs scrub-check.sh before every commit in this repo.
cd "$(git rev-parse --show-toplevel)"
printf '#!/usr/bin/env bash\nexec scripts/scrub-check.sh\n' > .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit scripts/scrub-check.sh
echo "pre-commit scrub check installed"
