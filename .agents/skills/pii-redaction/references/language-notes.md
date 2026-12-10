# Language notes

The specification is language-neutral. This page lists library choices and the traps that make one language's output differ from another's, or make the vault unsafe. It covers R and Python. For another language, apply the same checks.

## Checking the runtime

| Language | Runtime check | Libraries needed |
|---|---|---|
| R | `Rscript --version` | `jsonlite`, `openssl` (AES, HMAC, random bytes, base64). Check with `Rscript -e 'requireNamespace("openssl")'` |
| Python | `python3 --version`, 3.9 or later | Standard library (`csv`, `hmac`, `hashlib`, `secrets`, `zlib`, `base64`, `json`) plus AES: the `cryptography` package, or the `openssl` command line tool through `subprocess` |

Install nothing without the user's agreement.

## Cryptography traps (both languages)

- **Do not use AES-GCM from the R `openssl` package.** In `openssl` 2.4.2, `aes_gcm_encrypt()` returns the ciphertext without the authentication tag, and `aes_gcm_decrypt()` accepts a changed ciphertext without an error. That is why the spec uses AES-256-CBC with a separate HMAC-SHA256 tag (encrypt-then-MAC).
- **Check the tag before decrypting**, and stop on a mismatch. Never decrypt first "to see".
- **Use a cryptographic random generator** for the key and the IV: `openssl::rand_bytes()` in R, `secrets.token_bytes()` in Python. Never `sample()`, `runif()` or `random`.
- **Never reuse an IV.** Every sealing draws a new one.
- **Keep the key out of the project.** Refuse a key path inside the project root, after resolving symbolic links (on macOS `/var` is `/private/var`).
- **Create the key with restrictive permissions**: set the umask to `077` (R `Sys.umask("077")`, Python `os.umask(0o077)`) before creating the folder and file, then restore it.
- **Do not write decrypted values to a temporary file inside the project.** Parse the plaintext in memory.

## R

- **HMAC:** `openssl::sha256(x, key = k)`. With a raw `x` it returns a raw hash; with a character vector it is vectorised and returns lower-case hex strings. Call `enc2utf8()` on text first so the bytes hashed are UTF-8. Strip the `hash` class with `attributes(r) <- NULL` before comparing raw vectors.
- **AES:** `openssl::aes_cbc_encrypt(data, key, iv)` and `aes_cbc_decrypt()`. They apply PKCS#7 padding, like the `openssl enc` tool. The result carries an `iv` attribute: strip it before hashing or encoding.
- **zlib:** `memCompress(x, type = "gzip")` writes a zlib (RFC 1950) stream despite its name, and `memDecompress(x, type = "gzip")` reads one. Python's `zlib.compress()` and `zlib.decompress()` read and write the same format.
- **Base64:** `openssl::base64_encode()` (no line breaks by default) and `base64_decode()`.
- **Read CSVs** with `read.csv(path, colClasses = "character", na.strings = character(0), strip.white = FALSE, check.names = FALSE, encoding = "UTF-8", quote = "\"", comment.char = "")`. The defaults turn `NA` and empty fields into missing values and rename duplicate or unusual headers.
- **Build rows** with `do.call(paste, c(unname(lapply(df, quote_fn)), sep = ","))`. Without `unname()`, a column called `sep` or `collapse` is taken as an argument of `paste`.
- **Do not write CSVs with `write.csv` or `readr::write_csv`.** Use the spec's quoting rule and `writeBin()` the UTF-8 bytes, so every line ends with LF.
- **Letters for the name shape:** `\p{L}` with `perl = TRUE`.
- **Lower case** with `tolower()` under a UTF-8 locale. In another locale, non-ASCII names may lower-case differently and give different tokens: warn the user.
- **Sorting:** `sort(x, method = "radix")` and `order(..., method = "radix")` give code-point order. Plain `sort()` uses the locale.
- **R has no constant-time comparison.** `identical()` on the raw tags is acceptable here because the vault is checked offline on the user's own machine.

## Python

- **HMAC:** `hmac.new(key, msg, hashlib.sha256)`. Compare tags with `hmac.compare_digest()`.
- **AES with `cryptography`:** `Cipher(algorithms.AES(k_enc), modes.CBC(iv))`, with `cryptography.hazmat.primitives.padding.PKCS7(128)` for padding. Unlike R and `openssl enc`, it does not pad for you.
- **AES without `cryptography`:** pipe the bytes through `openssl enc -aes-256-cbc -K <hex k_enc> -iv <hex iv>` (add `-d` to decrypt) with `subprocess.run(..., input=data, capture_output=True, check=True)`. It pads with PKCS#7. The key is then briefly visible to other local users in the process list, so prefer `cryptography` on a shared machine.
- **Read CSVs** with `csv.reader(open(path, newline="", encoding="utf-8"))`. It returns `[]` for an empty line: treat it as one empty field.
- **Write CSVs** with a small quoting function, not `csv.writer` (it quotes some fields the spec does not and writes CRLF by default).
- **Letters for the name shape:** the standard `re` module has no `\p{L}`. Use `[^\W\d_]` for one letter.
- **Lower case** with `str.lower()`.
- **Sorting:** `sorted()` on strings is already code-point order.
- **JSON:** `json.dump(obj, f, indent=2, ensure_ascii=False)` then a final newline.

## Opening a vault without R or Python

With the key file and the `openssl` tool, a person can check and open a vault by hand: derive `k_enc` and `k_mac` with `openssl dgst -sha256 -mac HMAC -macopt hexkey:<hex K>`, check the tag the same way over the AAD, IV and ciphertext, then `openssl enc -d -aes-256-cbc -K <hex k_enc> -iv <hex iv>` and decompress the zlib stream. The `decrypt` mode of the generated script does all of this, so use it when it is available.
