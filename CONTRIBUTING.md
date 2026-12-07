# Contributing

For general contributions, please open an issue on GitHub using one of the below templates:
- [Bug Report](https://github.com/ChrisCarini/intellij-platform-plugin-verifier-action/issues/new?assignees=&labels=&template=bug_report.md&title=)
- [Feature Request](https://github.com/ChrisCarini/intellij-platform-plugin-verifier-action/issues/new?assignees=&labels=&template=feature_request.md&title=)

## Testing the action

Run `python3 tests/test_action.py -v` from the repository root on Linux with Bash, a JDK (`java`, `javac`, `jar`),
`jq`, `zip`, and `unzip`. The tests run `entrypoint.sh` in temporary workspaces. Local fixtures stand in for
GitHub and JetBrains downloads: the entrypoint unpacks tiny IDE archives and invokes a verifier JAR that reports
its arguments and simulates verifier results. No token or network access is needed.

On pull requests and pushes to `main`, CI also runs the checked-out Docker action via `uses: ./` with both the
default workflow token and an explicit `github-token` input. The fixtures check that only GitHub API requests
receive the bearer token, without logging its value. A subsequent step reads the published verifier log to
check which plugin, IDE, and optional flags reached the verifier.

## New Version Release Procedure

1. Navigate to
   the [GitHub Releases page for ChrisCarini/intellij-platform-plugin-verifier-action](https://github.com/ChrisCarini/intellij-platform-plugin-verifier-action/releases)
2. Click `Draft a new release`
3. Enter the below information
    1. Ensure `Publish this Action to the GitHub Marketplace` is selected
    2. **version tag:** we follow the format `v<version>` (ie, `v1.0.1`)
    3. **target:** Likely targeting the `main` branch, but possible a different commit.
    4. **release title:** `Release v<version>` (ie, `Release v1.0.1`)
    5. **description:** Click the `Auto-generate release notes` - it makes life easier.
       <details><summary>Previously, we used the below template</summary>

         ```markdown
         <SHORT_DESCRIPTION_ONE_OR_TWO_SENTENCES> 

         ### Added

         1. N/A

         ### Upgrade

         1. N/A

         ### Fixed

         1. N/A
         ```
         (**Note:** Update the `Added`, `Upgrade`, and `Fixed` sections as needed, linking to GitHub PRs/Issues when
         appropriate.)

      </details>
4. Click `Publish Release`
5. The `latest` tag is automatically updated to the release commit by the
   [Update `latest` tag on release](/.github/workflows/update-latest-tag.yml) workflow.
   <details><summary>Manual steps (for reference)</summary>

   ```shell
   git tag -d latest && git push origin :refs/tags/latest && git tag latest main && git push origin latest
   ```

   </details>
