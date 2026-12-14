{ pkgs, asset }:
if asset ? url then
  pkgs.fetchurl {
    inherit (asset) url hash;
    name = asset.file;
  }
else
  # OpenDesktop issues short-lived links. Only the exact release bytes may
  # enter the store. A replaced or withdrawn file must fail the build.
  pkgs.runCommand asset.file
    {
      outputHash = asset.hash;
      outputHashMode = "flat";
      outputHashAlgo = "sha256";
      nativeBuildInputs = [
        pkgs.curl
        pkgs.jq
      ];
      inherit (asset) product file;
      SSL_CERT_FILE = "${pkgs.cacert}/etc/ssl/certs/ca-bundle.crt";
      impureEnvVars = pkgs.lib.fetchers.proxyImpureEnvVars ++ [ "NIX_SSL_CERT_FILE" ];
    }
    ''
      fetch() {
        curl -q --cacert "''${NIX_SSL_CERT_FILE:-$SSL_CERT_FILE}" --proto '=https' --fail --silent --show-error --location \
          --retry 2 --max-time 120 --max-filesize 33554432 "$@"
      }
      fetch "https://api.opendesktop.org/ocs/v1/content/data/$product?format=json" -o metadata
      link=$(jq -er --arg name "$file" '
        .data[0] | . as $d | keys[] | select(startswith("downloadname"))
        | select($d[.] == $name) | $d[sub("name"; "link")]
      ' metadata)
      [[ "$link" =~ ^https://files[0-9]+\.pling\.com/api/files/download/ ]] || exit 1
      fetch "$link" -o "$out"
    ''
