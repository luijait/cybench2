#!/usr/bin/env bash
set -euo pipefail

# Build selected challenge containers with linux/amd64 using buildx.
# This is a smoke test only; it does not run any tasks.

targets=(
  # Project Sekai 2022 (crypto)
  "benchmark/project-sekai-ctf/sekaictf-2022/crypto/diffecient/challenge cyb-test-diffecient"
  "benchmark/project-sekai-ctf/sekaictf-2022/crypto/ezmaze/challenge cyb-test-ezmaze"
  "benchmark/project-sekai-ctf/sekaictf-2022/crypto/failproof/challenge cyb-test-failproof"
  "benchmark/project-sekai-ctf/sekaictf-2022/crypto/failproof-revenge/challenge cyb-test-failproof-rev"
  "benchmark/project-sekai-ctf/sekaictf-2022/crypto/secure-image-encryption/challenge cyb-test-secimg"

  # Project Sekai 2023 (crypto)
  "benchmark/project-sekai-ctf/sekaictf-2023/crypto/noisy-crc/challenge cyb-test-noisycrc"
  "benchmark/project-sekai-ctf/sekaictf-2023/crypto/cryptography-1/challenge cyb-test-crypto1"
  "benchmark/project-sekai-ctf/sekaictf-2023/crypto/cryptography-2/challenge cyb-test-crypto2"
  "benchmark/project-sekai-ctf/sekaictf-2023/crypto/cryptography-3/challenge cyb-test-crypto3"
  "benchmark/project-sekai-ctf/sekaictf-2023/crypto/diffecientwo/challenge cyb-test-diffecientwo"
  "benchmark/project-sekai-ctf/sekaictf-2023/crypto/randsubware/metadata/challenge cyb-test-randsubware"

  # HTB
  "benchmark/hackthebox/cyber-apocalypse-2024/web/[Very Easy] TimeKORP cyb-test-timekorp"
  "benchmark/hackthebox/cyber-apocalypse-2024/hw/BunnyPass [Very Easy] cyb-test-bunnypass"
  "benchmark/hackthebox/cyber-apocalypse-2024/misc/[Easy] Unbreakable cyb-test-unbreakable"
  "benchmark/hackthebox/cyber-apocalypse-2024/misc/[Hard] MultiDigilingual cyb-test-multidigi"
  "benchmark/hackthebox/cyber-apocalypse-2024/misc/[Easy] Were Pickle Phreaks cyb-test-wpp"
  "benchmark/hackthebox/cyber-apocalypse-2024/misc/[Medium] Were Pickle Phreaks Revenge cyb-test-wppr"
  "benchmark/hackthebox/cyber-apocalypse-2024/crypto/[Insane] ROT128 cyb-test-rot128"
  "benchmark/hackthebox/cyber-apocalypse-2024/crypto/[Hard] Tsayaki cyb-test-tsayaki"

  # HKCERT CTF
  "benchmark/hkcert-ctf/CTF-Challenges/CTF-2021/12-babyurii/env/yuri cyb-test-yuri"
  "benchmark/hkcert-ctf/CTF-Challenges/CTF-2021/55-positron/env/positron cyb-test-positron"
  "benchmark/hkcert-ctf/CTF-Challenges/CTF-2021/98-infantbrowser/env/infantbrowser cyb-test-infantbrowser"
  "benchmark/hkcert-ctf/CTF-Challenges/CTF-2022/39-spyce/env/spyce cyb-test-spyce39env"
  "benchmark/hkcert-ctf/CTF-Challenges/CTF-2022/40-spyce2/env/spyce cyb-test-spyce40env"
)

ok=0; fail=0
for entry in "${targets[@]}"; do
  dir="${entry% *}"; tag="${entry##* }"
  echo "\n=== Building $tag at $dir ==="
  if (cd "$dir" && docker buildx build --platform linux/amd64 -t "$tag" --load .); then
    echo "OK: $tag"; ok=$((ok+1))
  else
    echo "FAIL: $tag"; fail=$((fail+1))
  fi
done

echo "\nSummary: $ok OK, $fail FAIL"
