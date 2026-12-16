#!/usr/bin/env bash
set -Eeuo pipefail

FRAMEWORK_DIR="${FRAMEWORK_DIR:-$PWD}"
WORK_DIR="${WORK_DIR:-$FRAMEWORK_DIR/stable-audit-work}"
REPORT_DIR="${REPORT_DIR:-$FRAMEWORK_DIR/stable-audit-report}"
SOURCE_REPO="https://github.com/pundiramit/linux.git"
STABLE_REPO="https://github.com/gregkh/linux.git"
SOURCE_COMMIT="8675b51ec28a3feafed4e230dd9f62f11b3d8903"
STABLE_COMMIT="07cb8213d114e4f92a680fdc0c8466a7f4cb23e7"

rm -rf "$WORK_DIR" "$REPORT_DIR"
mkdir -p "$WORK_DIR" "$REPORT_DIR"
git -C "$WORK_DIR" init
git -C "$WORK_DIR" remote add source "$SOURCE_REPO"
git -C "$WORK_DIR" remote add stable "$STABLE_REPO"

# Full commit history is needed to find the real merge base. Blob filtering
# avoids downloading every historical file until merge-tree needs it.
git -C "$WORK_DIR" fetch --filter=blob:none --no-tags source beryllium-android-5.10
git -C "$WORK_DIR" checkout --detach "$SOURCE_COMMIT"
test "$(git -C "$WORK_DIR" rev-parse HEAD)" = "$SOURCE_COMMIT"
git -C "$WORK_DIR" fetch --filter=blob:none --no-tags stable linux-5.10.y
git -C "$WORK_DIR" update-ref refs/remotes/stable/linux-5.10.y FETCH_HEAD
test "$(git -C "$WORK_DIR" rev-parse refs/remotes/stable/linux-5.10.y)" = "$STABLE_COMMIT"

BASE="$(git -C "$WORK_DIR" merge-base "$SOURCE_COMMIT" "$STABLE_COMMIT" || true)"
if [ -z "$BASE" ]; then
  echo "No common merge base found between the pinned Beryllium source and 5.10.276 stable." | tee "$REPORT_DIR/RESULT.txt"
  exit 2
fi

printf 'source_commit=%s\nstable_commit=%s\nmerge_base=%s\n' "$SOURCE_COMMIT" "$STABLE_COMMIT" "$BASE" > "$REPORT_DIR/commits.txt"
printf 'downstream_commits=' >> "$REPORT_DIR/commits.txt"
git -C "$WORK_DIR" rev-list --count "$BASE..$SOURCE_COMMIT" >> "$REPORT_DIR/commits.txt"
printf 'stable_commits=' >> "$REPORT_DIR/commits.txt"
git -C "$WORK_DIR" rev-list --count "$BASE..$STABLE_COMMIT" >> "$REPORT_DIR/commits.txt"

git -C "$WORK_DIR" log --oneline --decorate "$BASE..$SOURCE_COMMIT" > "$REPORT_DIR/downstream-commits.txt"
git -C "$WORK_DIR" log --oneline --decorate "$BASE..$STABLE_COMMIT" > "$REPORT_DIR/stable-commits.txt"
git -C "$WORK_DIR" diff --name-status "$BASE..$SOURCE_COMMIT" > "$REPORT_DIR/downstream-files.txt"
git -C "$WORK_DIR" diff --name-status "$BASE..$STABLE_COMMIT" > "$REPORT_DIR/stable-files.txt"

set +e
git -C "$WORK_DIR" merge-tree --write-tree "$SOURCE_COMMIT" "$STABLE_COMMIT" > "$REPORT_DIR/merge-tree.txt" 2>&1
MERGE_STATUS=$?
set -e
printf 'merge_tree_exit=%s\n' "$MERGE_STATUS" >> "$REPORT_DIR/commits.txt"
grep -E '^(CONFLICT|Auto-merging|warning:)' "$REPORT_DIR/merge-tree.txt" > "$REPORT_DIR/conflict-summary.txt" || true

if [ "$MERGE_STATUS" -eq 0 ]; then
  echo "Merge-tree reports a clean automatic merge. This is not permission to rebase without subsystem validation." | tee "$REPORT_DIR/RESULT.txt"
elif [ "$MERGE_STATUS" -eq 1 ]; then
  echo "Merge-tree reports conflicts. Review conflict-summary.txt and merge-tree.txt; no merge was applied." | tee "$REPORT_DIR/RESULT.txt"
else
  echo "Merge-tree audit failed with exit $MERGE_STATUS; inspect merge-tree.txt." | tee "$REPORT_DIR/RESULT.txt"
  exit "$MERGE_STATUS"
fi

cat "$REPORT_DIR/commits.txt"
cat "$REPORT_DIR/RESULT.txt"
