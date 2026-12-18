"""
Co-plegamiento Crog2_031639 (inhibidor Kunitz, Caligus rogercresseyi)
con el dominio serina proteasa del factor B del complemento (Salmo salar, LOC106602980).

Uso:
    modal run boltz_cofolding.py

Los pesos de Boltz-2 quedan en un Volume, asi que solo se descargan la primera vez.
Los resultados se escriben en el Volume "boltz-salida" y se bajan al final.
"""
import modal

GPU = "A100-40GB"      # ~$2.10/h; "L40S" es algo mas barato y suele bastar
SEEDS = [1, 2, 3]      # tres semillas, como en la campana original
DIFFUSION_SAMPLES = 5

image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("wget")
    .pip_install("boltz==2.2.1")
)

app = modal.App("boltz-caligus-salmon", image=image)
weights = modal.Volume.from_name("boltz-pesos", create_if_missing=True)
output = modal.Volume.from_name("boltz-salida", create_if_missing=True)

FASTA = """>A|protein|
FTVTNCRLPKEHGPCRALLLRYFYNKDTKKCEEFEYGGCFGNANNFNSLQSCQNACK
>B|protein|
KVVGLCGLHRNYDHDTADTIRVRYPWMARIIIPHEDGSYGKCMGSLVTPRFILSAAHCFKFTDTADKIKVTIGKNQVLTGSRLILHPNYDIKAKEKEGIKEFYDYDVALIELKSDVDISINTRPICIPCTKETSGALRLAGEGITCKQQEELLLKNPIEEVSFMSHDKDRGNNKDQRSDAKLKLQDQRETCIELATKVDGITPDNLKDVVTENFLCSGGRQPTRDHVACKGDSGGALFKDYDDYRTIQVGLISWGTVNLCPDGNNDVQQESDDDSRDFHINLFKVVPFLKKHLGDDTQDYAPLQFLDK
"""


@app.function(
    gpu=GPU,
    volumes={"/pesos": weights, "/salida": output},
    timeout=60 * 60,
)
def predecir(seed: int) -> str:
    import pathlib, subprocess

    entrada = pathlib.Path("/tmp/complejo.fasta")
    entrada.write_text(FASTA)
    destino = f"/salida/seed{seed}"

    subprocess.run(
        [
            "boltz", "predict", str(entrada),
            "--use_msa_server",                 # manda las secuencias al servidor publico de MMseqs2
            "--cache", "/pesos",
            "--out_dir", destino,
            "--seed", str(seed),
            "--diffusion_samples", str(DIFFUSION_SAMPLES),
            "--output_format", "mmcif",
            "--write_full_pae",
        ],
        check=True,
    )
    weights.commit()
    output.commit()
    return destino


@app.local_entrypoint()
def main():
    for destino in predecir.map(SEEDS):
        print("listo:", destino)
    print("\nBajar los resultados con:")
    print("  modal volume get boltz-salida / ./resultados_boltz")
