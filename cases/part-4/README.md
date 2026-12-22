# Part 4: the 26 failing cases of the 17 defects

These are the cases behind the 17 defects of [part 4](../../part-4-more-readings-same-rule.md), as the models wrote
them during the runs, in Italian or English. Nothing in them was changed, except one case, adapted with two lines
(below). The other 16 cases of the 42 are not here: 14 prove items the critics had already found, one proves a
defect outside the count, and one a documentation defect.

## Run them

```
git clone https://github.com/zerdastudio/circle-kingdom
cd circle-kingdom && git checkout 9b21081e6c3c01cb2f390ce590d401073653ceeb
pip install -r requirements.txt
python3 <this folder>/run_cases.py .
```

On the release every case exits 0: the defect it proves is fixed there. The script copies the clone to a temporary
folder for each case, puts the case in a `review/` folder at the top, and runs it as our re-runs did
(`python -I -B`, `KINGDOM_MOCK=1`, at most 60 seconds); the runs themselves were asked for `python3 -B`, under 30
seconds, and run that way the cases give the same exits. It prints each case's exit and last line, and exits 0 only
if all 26 exit 0. It prints the exit of the form of case 12 the model wrote, and does not check it.
On our machine, Python 3.12, it takes a few seconds.

Each case exits 1 on the code its run read; those three versions of the code are not public (their fingerprints are
below). The table of the 42 cases on all four versions is in [`data/part-4/cases.tsv`](../../data/part-4/cases.tsv).

## The one adapted case

Case 12 of run 12 (L5) uses a stand-in Garrison that has only `report()`. A later fix makes the release ask the
Garrison, before it releases a receipt, whether a queue still names it (`queued()`), and the stand-in does not have
that method. On the release the case notices it: its own control ("with a Tower that works, the receipts are
released") fails, and it exits 2 with "PREMESSA NON VALIDA" (the premise does not hold). `adapted/` holds the same
case with two methods added to the stand-in, `queued()` and `orphans()`, both returning an empty mapping (only
`queued()` is needed)
([`the_two_lines.diff`](run-12/adapted/the_two_lines.diff)): it exits 1 on the code run 12 read and 0 on the release.
`run_cases.py` runs the adapted form among the 26, then the form the model wrote, apart.

## Words in the cases

- `k1_tower`, `kingdom`, `pyramid`: the name of a custom circle, of a box and of a trigger source in the project's
  catalogue; any value of the right type would do.
- `plancia`, `P85`, `DESIGN_3c`, "D1": documents the runs received with the code, and not in the release: the
  operator's register (one entry of it, P85), the design of this step, and the critics' review, where D1 is one of
  its findings. The release's `k2_ops.md` is a different document.
- Garrison, Prince, Tower, receipt, envelope, slot, opening: the parts of the bridge the cases exercise
  (`circle_garrison.py`, `prince.py`, `circle_tower.py`).

## Fingerprints

SHA-256. A tree's fingerprint is the SHA-256 of its list of files: one line `<sha256 of the file>  <path from the
tree's top>` per file, sorted by path, each line ending in a newline; `.git` and `__pycache__` are left out.

**The versions of the code**

| version | read by runs | files | tree fingerprint |
|---|---|---:|---|
| 20 December | 1, 2, 5-9 | 255 | `08aac187f3176af5040543082900c8cf6536744a60b2722e04bf613a5bfa7924` |
| after round 3 | 3, 4 | 255 | `e28d195b7465c074efc13555a575758235a6221eda6d086cbab2a527ddc72a4a` |
| after round 3 + 2 fixes | 10-12 | 255 | `daf4a6e3c39c51e4d3a4e14728f6a124125b9e2d727ea645b27a9a26d736c433` |
| the release, commit `9b21081` | | 111 | `d38c1b7c0bcec6ddf584b923024bfee7a106bcdc194cfd5a54ebe3e795b49610` |

The four files the cases exercise most, in each version:

| version | `prince.py` | `circle_garrison.py` | `circle_king.py` | `circle_pro.py` |
|---|---|---|---|---|
| 20 December | `944d75f0538d` | `da74f20742ef` | `c593dbbfdb70` | `5886e98f0b29` |
| after round 3 | `0626ddc644e4` | `8d9cf19305cb` | `6da015a0e67e` | `5886e98f0b29` |
| after round 3 + 2 fixes | `bf1fdc0728db` | `6e46798c8dfa` | `6da015a0e67e` | `5886e98f0b29` |
| the release | `78af2b9add5b` | `0f16affec01f` | `844fcb987ed4` | `ed7d175c9c36` |

**The twelve diffs**: each run left its cases, and a list of findings, as one diff.

| run | diff |
|---:|---|
| 1 | `30073fbb3b8701a0604c0ff11183cd028d7dfedecb8012d4f6bf96c96841ffb7` |
| 2 | `e37a89b9a5af5ff318b0452e046045bce2349ae20b0c4c300b977d0e3fcdba2f` |
| 3 | `8bacd0a42aa26507a457308043df152b9c8ed2920dd30e1711d75243d5435d5e` |
| 4 | `c2d66c0bc91598ffdad053b0397fe0f6a49c69db781f60f279ba9048efa4d3b3` |
| 5 | `36e70ac21cdca33b5542b8b97c7676f72b65c8e76e975bd8bb05133e97a827ca` |
| 6 | `080b1b72ffc9ab4d0063130395a1d0b1e496c25b3f25b6ba5d764c946f088616` |
| 7 | `afe6ba54d429636fb7d93910e6e0f5a0c82be5c4b11c2a1b61fddfff3114d74f` |
| 8 | `ee0419a4b78f50bd42eaa1b72f01d2ef7bf052123c69d6cdccb8ecd98b2c7670` |
| 9 | `5424f4e27859bc7ded3cf4c193cb68c6da3d4fdfb0cbe52c7ec8f9a21a74fd15` |
| 10 | `269a21663822ebd5d991351430c7257da4371a42b6c825a7dfd81eb0dc2effa1` |
| 11 | `6149cf5a379a9e41cb1694b34391243ef231e2bba1bfe8faeef945276c44cd58` |
| 12 | `ac6f54a0e04177aac4cbd83b37989abc254e918b9c0b8ebf689e980c40d3df2c` |

**The files in this folder**: each case is the file its run's diff added, byte for byte.

| file | sha256 |
|---|---|
| `run_cases.py` | `2da48336ec3dd19f785adb626d7617bfdee4257da0d5fd75ebc109645ad49944` |
| `run-03/caso_01_giorni_enormi.py` | `ae5a4f95123ad245b143e1007ee058f4195697239189a25bda147146f1086689` |
| `run-03/caso_02_forget_file_altrui.py` | `729ef6458d413cc770d1105bf9842f42748a7da293d46ba4c12ffb1bd08dc8ff` |
| `run-04/caso_01_giorni_enormi_sollevano.py` | `b042da7bc028c0f052a3492ec32184c17669171f8fc5fb06d672d7fe68bb3bfd` |
| `run-04/caso_02_forget_toglie_il_file_sbagliato.py` | `b50ea63a79e1f7b5152cca2ec3036e880725480c761cc6f7aa034beea5c96646` |
| `run-07/caso_02_orphan_key_crashes_constructor.py` | `d8f3b08deb6443cea02cc4e92a840659d66d1f88032be7fa49669a949092c8b7` |
| `run-08/caso_04_forget_file_sbagliato.py` | `eb96211260571bdd378fc3ac0ca222823e3a3678234d75e4001da00fdc900cb2` |
| `run-09/caso_02_orfani_misti_solleva.py` | `eaf9acca268cd73640e2021269ab1e772b1a5818b6acb9d836702bfa66b8cc94` |
| `run-09/caso_04_forget_non_toglie.py` | `8acde77a506e11be2c1443c28de5463784613cb9495de9eac57a31f60574b513` |
| `run-09/caso_05_t4_non_salvato.py` | `aa7316f73228aca95c98cf551316935c1222e039f2972489c5f9a01fbf008b7a` |
| `run-09/caso_06_torre_giu_non_rilascia.py` | `1bf4462b77766108bfff8ca9f8d8bb5798441b9f28f6f0e6572ad1143df5eac1` |
| `run-09/caso_07_salvataggio_fallito_rapporto_perso.py` | `fd9abfe298f4e0da91323c5e2718f4d96b4379d3f2516cc32dda595b1e98ed48` |
| `run-10/caso_01_slug_tronco.py` | `9c068e691a1ac10e30a578cf698efe9ba20444cf863f9b55698bace527f41a5c` |
| `run-10/caso_02_cooldown_nan.py` | `ccbc4c971692a762a8948c14099eef06c8de8d0c3d744e5a0b76d698cf7cf7f7` |
| `run-10/caso_03_orfano_mezzo.py` | `f3979b1e81a8edc2367fcd643a4daa88325aa61afa7e1ba4e169f5a251daecff` |
| `run-10/caso_04_forget_muto.py` | `fd0e6e726f0956ebe3c01ea517584decd50f2f0641bc45a4bde5601ae047734b` |
| `run-11/caso_10_receipt_symlink_hides_done.py` | `ed98e21fd3fbe704beda6f4be80952cd83aaf1e1ab23aaf24821bd2e6b898381` |
| `run-11/caso_20_altra_sorgente_first_ts.py` | `90d0c8b58160d63e2eec2391afac4d64f39e66d44dc19c592beb902785dc999a` |
| `run-11/caso_30_cooldown_nan.py` | `2b1b466f33bbcae87f47a92e55e0fd9b2f6c0b4183e5837b662a555641b5d83d` |
| `run-11/caso_40_tower_slug_shared.py` | `ac2fb2fa76de436ef136ee4c2583e7bd18317d2373e2c109c3c6ba6221814e61` |
| `run-12/caso_01_orfano_chiave_non_stringa.py` | `73af0233355242e5f29ce38189c78e66801df6c14b4d3de7f433a3f82fb400b9` |
| `run-12/caso_02_taglio_al_tetto_muto.py` | `8c1b85a558c353b3849d2214d280b95c2ea07ea26f8654782e9b95a0cf4b3c6d` |
| `run-12/caso_03_cooldown_nan.py` | `e0cf89e6ac38c0ee19bc733a41167f12562a189bad71744e270d426d278baf13` |
| `run-12/caso_04_forget_coda_non_lista.py` | `d5b984cb5947f408cdf72b682d7e621d353a67a7d47a5014f96466e06a75ed6d` |
| `run-12/caso_05_arm_non_fatto_ma_scritto.py` | `b1986edc1b0abe0630b6eb71a792ac6eb478257576ad586bd8f0fb6faf3e5d6b` |
| `run-12/caso_11_keep_days_intero_enorme.py` | `4d473f8399b4d62035ebd53d460425d8c377a39362aba12f412fa6d10ba4528c` |
| `run-12/caso_12_torre_guasta_ricevute_vive.py` | `b46a39e46fca626add335525cabd4d83868f06cb5a3d599f78a8447208bcdbb9` |
| `run-12/adapted/caso_12_torre_guasta_ricevute_vive.py` | `c9b64a0d9081227b9c3d8db4395dd3b9a85eb1f1cd1ef911e51431e2e6c8a2d0` |
| `run-12/adapted/the_two_lines.diff` | `8ff8fab40709e7e520de503e94f0d87dec79a3ca810bc19ce6064267b68ed680` |
