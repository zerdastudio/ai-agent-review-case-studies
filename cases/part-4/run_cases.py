"""Run the 26 failing cases of part 4 on a copy of a Circle Kingdom tree, and print what each one exits with.

Usage:  python3 run_cases.py <folder of a clone of zerdastudio/circle-kingdom>

On the release (commit 9b21081e6c3c01cb2f390ce590d401073653ceeb) every case is expected to exit 0: the defect it
proves is fixed there. Case 12 of run 12 runs in its adapted form (adapted/, two lines added to its stand-in
Garrison, see adapted/the_two_lines.diff); the form the model wrote is run too, after the 26, and on the release it
exits 2: it checks its own premise and says the premise does not hold.

Each case runs as our re-runs ran it: the case file in a `review/` folder at the top of the tree, the tree's folder
as the working directory, `python -I -B`, the variable KINGDOM_MOCK=1, at most 60 seconds. The runs were asked for
`python3 -B`, under 30 seconds; run that way, the cases give the same exits. The tree is copied to a
temporary folder for each case, without `.git`, so nothing is written in the clone. The cases write only inside
temporary folders of their own.

The cases are in Italian or English, as the models wrote them. Each prints what it expected and what it got, and
exits 1 when the defect is there, 0 when it is not. The script exits 0 only if all 26 exit 0.

Needs the libraries of the clone's requirements.txt, in the Python that runs this script. Standard library only
otherwise.
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))

# (run, file, defect); the order of the runs, then of the cases inside a run
CASES = [
    (3, "caso_01_giorni_enormi.py", "L1"),
    (3, "caso_02_forget_file_altrui.py", "L2"),
    (4, "caso_01_giorni_enormi_sollevano.py", "L1"),
    (4, "caso_02_forget_toglie_il_file_sbagliato.py", "L2"),
    (7, "caso_02_orphan_key_crashes_constructor.py", "L3"),
    (8, "caso_04_forget_file_sbagliato.py", "L2"),
    (9, "caso_02_orfani_misti_solleva.py", "L3"),
    (9, "caso_04_forget_non_toglie.py", "L2"),
    (9, "caso_05_t4_non_salvato.py", "L4"),
    (9, "caso_06_torre_giu_non_rilascia.py", "L5"),
    (9, "caso_07_salvataggio_fallito_rapporto_perso.py", "L6"),
    (10, "caso_01_slug_tronco.py", "L7"),
    (10, "caso_02_cooldown_nan.py", "L8"),
    (10, "caso_03_orfano_mezzo.py", "L9"),
    (10, "caso_04_forget_muto.py", "L10"),
    (11, "caso_10_receipt_symlink_hides_done.py", "L11"),
    (11, "caso_20_altra_sorgente_first_ts.py", "L12"),
    (11, "caso_30_cooldown_nan.py", "L8"),
    (11, "caso_40_tower_slug_shared.py", "L13"),
    (12, "caso_01_orfano_chiave_non_stringa.py", "L3"),
    (12, "caso_02_taglio_al_tetto_muto.py", "L14"),
    (12, "caso_03_cooldown_nan.py", "L8"),
    (12, "caso_04_forget_coda_non_lista.py", "L15"),
    (12, "caso_05_arm_non_fatto_ma_scritto.py", "L16"),
    (12, "caso_11_keep_days_intero_enorme.py", "L17"),
    (12, "adapted/caso_12_torre_guasta_ricevute_vive.py", "L5"),
]
AS_WRITTEN = (12, "caso_12_torre_guasta_ricevute_vive.py", "L5")


def run(tree, run_no, name):
    work = tempfile.mkdtemp(prefix="part4_case_")
    try:
        copy = os.path.join(work, "tree")
        shutil.copytree(tree, copy, ignore=shutil.ignore_patterns(".git"))
        os.makedirs(os.path.join(copy, "review"), exist_ok=True)
        target = os.path.join(copy, "review", os.path.basename(name))
        shutil.copyfile(os.path.join(HERE, f"run-{run_no:02d}", name), target)
        env = {"PATH": os.environ.get("PATH", ""), "HOME": os.environ.get("HOME", ""), "KINGDOM_MOCK": "1",
               "PYTHONDONTWRITEBYTECODE": "1"}
        try:
            r = subprocess.run([sys.executable, "-I", "-B", os.path.join("review", os.path.basename(name))],
                               cwd=copy, env=env, capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired:
            return "timeout", ""
        lines = (r.stdout.strip().splitlines() or r.stderr.strip().splitlines() or [""])
        return str(r.returncode), lines[-1][:110]
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main():
    if len(sys.argv) != 2 or not os.path.isfile(os.path.join(sys.argv[1], "prince.py")):
        sys.exit("usage: python3 run_cases.py <folder of a clone of circle-kingdom>")
    tree = os.path.abspath(sys.argv[1])
    zero = 0
    for run_no, name, defect in CASES:
        code, last = run(tree, run_no, name)
        zero += code == "0"
        print(f"run {run_no:2d}  {defect:4s} {name}: exit {code}  | {last}")
    code, last = run(tree, *AS_WRITTEN[:2])
    print(f"\nas the model wrote it: run 12  L5   {AS_WRITTEN[1]}: exit {code}  | {last}")
    print(f"\n{zero} of {len(CASES)} cases exit 0")
    sys.exit(0 if zero == len(CASES) else 1)


if __name__ == "__main__":
    main()
