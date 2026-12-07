# Sourced via BASH_ENV only in tests. Serve tiny local artifacts instead of contacting upstream.
curl() {
  local url output content_type authorization='' expected_authorization=''
  local maven=https://packages.jetbrains.team/maven/p/intellij-plugin-verifier/intellij-plugin-verifier
  local ides=https://www.jetbrains.com/intellij-repository
  while (( $# )); do
    case "$1" in
      --output) output=$2; shift ;;
      --header|-H)
        if [[ ${2,,} == authorization:* ]]; then authorization=$2; fi
        shift ;;
      https://*) url=$1 ;;
    esac
    shift
  done

  printf '%s\n' "$url" >> "$GITHUB_WORKSPACE/fixture-requests.log"
  if [[ $url == https://api.github.com/* && -n ${TEST_EXPECTED_TOKEN:-} ]]; then
    expected_authorization="Authorization: Bearer $TEST_EXPECTED_TOKEN"
  fi
  if [[ $authorization != "$expected_authorization" ]]; then
    echo "Unexpected Authorization header for $url" >&2
    return 2
  fi

  case "$url" in
    https://api.github.com/repos/JetBrains/intellij-plugin-verifier/releases/latest)
      if [[ ${TEST_RELEASE_UNAVAILABLE:-} == true ]]; then
        printf '{"response_code":0}\n'
        return 7
      fi
      printf '%s\n' '{"tag_name":"v1.300","assets":[{"name":"fixture-verifier.jar","browser_download_url":"https://fixtures.invalid/verifier.jar"}]}' > "$output"
      content_type='application/json; charset=utf-8' ;;
    https://api.github.com/rate_limit)
      echo '{}' > "$output"
      content_type='application/json' ;;
    https://fixtures.invalid/verifier.jar|\
    "$maven"/org/jetbrains/intellij/plugins/verifier-cli/1.255/verifier-cli-1.255-all.jar)
      javac -d "$HOME" "$(dirname "${BASH_SOURCE[0]}")/FixtureVerifier.java" >&2 || return 1
      jar cfe "$output" FixtureVerifier -C "$HOME" FixtureVerifier.class >&2 || return 1
      content_type='application/octet-stream' ;;
    "$ides"/releases/com/jetbrains/intellij/idea/ideaIC/2019.3/ideaIC-2019.3.zip|\
    "$ides"/snapshots/com/jetbrains/intellij/pycharm/pycharmPC/LATEST-EAP-SNAPSHOT/pycharmPC-LATEST-EAP-SNAPSHOT.zip)
      if [[ ${TEST_INVALID_ZIP:-} == true ]]; then
        echo 'Not a ZIP archive' > "$output"
      else
        echo 'fixture IDE' > "$HOME/build.txt"
        zip -qj "$output" "$HOME/build.txt" || return 1
      fi
      content_type='application/zip' ;;
    *) echo "Unexpected download: $url" >&2; return 1 ;;
  esac
  printf '{"response_code":200,"content_type":"%s"}\n' "$content_type"
}
