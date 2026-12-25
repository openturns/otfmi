from pathlib import Path
import shlex
import tempfile
import subprocess
import shutil
import sys


def mo2fmu(
    path_mo,
    path_fmu=None,
    fmuType="cs",
    version="2.0",
    libs=[],
    platforms=["static"],
    verbose=False,
):
    """
    Export a model .mo to .fmu.

    Uses ``omc --export-fmu`` (OpenModelica >= 1.28).

    Parameters
    ----------
    path_mo : str or path-like
        Path to the source model file
    path_fmu : str or path-like, default=None
        Path to the destination FMU file
        If not provided write it in the current directory
    fmuType : str, default="cs"
        model type, either me (model exchange), cs (co-simulation),
        me_cs (both model exchange and co-simulation)
    version : str, default="2.0"
        fmi version, one of "1.0", "2.0", "3.0"
    libs : list of str, default=[]
        List of required libraries passed to omc
    platforms : list of str, default=[static]
        List of target platforms
    verbose : bool, default=False
        Verbose output
    """

    p_mo = Path(path_mo)
    if not p_mo.exists():
        raise FileNotFoundError(f"model file {path_mo} does not exist")
    # assume the model name is the file name
    model_name = p_mo.stem
    p_fmu = Path.cwd() / (model_name + ".fmu") if path_fmu is None else Path(path_fmu)
    if not isinstance(fmuType, str):
        raise TypeError("fmuType must be of type str")
    if version not in ("1.0", "2.0", "3.0"):
        raise ValueError("version must be one of '1.0', '2.0', '3.0'")

    try:
        libs_list = [str(x) for x in libs]
    except Exception:
        raise TypeError("libs must be a sequence of str")
    try:
        platforms_list = [str(x) for x in platforms]
    except Exception:
        raise TypeError("platforms must be a sequence of str")

    # check omc can be run
    try:
        cp = subprocess.run(["omc", "--version"], check=True, capture_output=True)
        if verbose:
            print("omc version:", cp.stdout.decode(errors="replace"), file=sys.stderr)
    except subprocess.CalledProcessError as cpe:
        out = (cpe.stdout or b"") + (cpe.stderr or b"")
        print(
            "Error occurred detecting the OpenModelica compiler omc:",
            out.decode(errors="replace"),
            file=sys.stderr,
        )
        raise cpe

    workdir = Path(tempfile.mkdtemp())
    try:
        cmd = [
            "omc",
            "--export-fmu",
            "-i",
            model_name,
            f"--fmuType={fmuType}",
            f"--fmiVersion={version}",
        ]
        if platforms_list:
            cmd.append("--fmuPlatforms=" + ",".join(platforms_list))
        cmd.append(str(p_mo.resolve()))
        cmd += libs_list

        if verbose:
            print(shlex.join(cmd), file=sys.stderr)
        # omc exits with 0 even on failure, so check the FMU below
        cp = subprocess.run(cmd, capture_output=True, cwd=workdir)
        if verbose:
            if cp.stdout:
                print(cp.stdout.decode(errors="replace"), file=sys.stderr)
            if cp.stderr:
                print(cp.stderr.decode(errors="replace"), file=sys.stderr)

        # check the fmu has actually been generated
        temp_fmu = workdir / (model_name + ".fmu")
        if not temp_fmu.exists():
            if cp.stdout:
                print(cp.stdout.decode(errors="replace"), file=sys.stderr)
            if cp.stderr:
                print(cp.stderr.decode(errors="replace"), file=sys.stderr)
            raise RuntimeError(f"omc failed to generate the FMU file {temp_fmu}")

        shutil.move(temp_fmu, p_fmu)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
