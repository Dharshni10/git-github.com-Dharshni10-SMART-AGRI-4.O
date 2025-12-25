import os
import json
import tempfile
from pathlib import Path

def run_notebook(nb_path, image_path, output_nb=None, timeout=600):
    """
    Run a Jupyter notebook using papermill, passing `image_path` as a parameter.

    The notebook is expected to write a small JSON file named `prediction.json`
    in the same directory (or print a JSON string prefixed with PREDICTION_JSON:),
    otherwise this function will attempt to parse the executed notebook outputs.

    Returns: dict with at least 'label' and 'confidence' keys, or raises on failure.
    """
    try:
        import papermill as pm
        import nbformat
    except Exception as e:
        raise RuntimeError("papermill and nbformat are required to run notebooks") from e

    nb_path = Path(nb_path)
    if not nb_path.exists():
        raise FileNotFoundError(f"Notebook not found: {nb_path}")

    if output_nb is None:
        fd, out_path = tempfile.mkstemp(suffix=".ipynb")
        os.close(fd)
        output_nb = out_path

    params = {"image_path": str(image_path)}

    pm.execute_notebook(str(nb_path), output_nb, parameters=params, kernel_name=None)

    # First: look for prediction.json in notebook directory
    pred_file = nb_path.parent / "prediction.json"
    if pred_file.exists():
        with open(pred_file, 'r', encoding='utf-8') as f:
            return json.load(f)

    # Otherwise parse executed notebook outputs for a JSON marker
    nb = nbformat.read(output_nb, as_version=4)
    for cell in reversed(nb.cells):
        outputs = cell.get('outputs', [])
        for out in outputs:
            # look for text output
            text = None
            if out.get('output_type') == 'stream':
                text = out.get('text')
            elif out.get('output_type') in ('execute_result', 'display_data'):
                data = out.get('data', {})
                text = data.get('text/plain')

            if not text:
                continue

            # marker approach: notebook can print 'PREDICTION_JSON: {...}'
            marker = 'PREDICTION_JSON:'
            if marker in text:
                try:
                    j = text.split(marker, 1)[1].strip()
                    return json.loads(j)
                except Exception:
                    continue

            # otherwise try plain JSON blob
            try:
                return json.loads(text)
            except Exception:
                continue

    raise RuntimeError('Prediction not found in notebook outputs or prediction.json')
