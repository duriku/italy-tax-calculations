# from project root
python3.11 -m venv .venv-tax
source .venv-tax/bin/activate

python -m pip install -U pip
python -m pip install "numpy==2.0.2" "pandas==2.2.3"

python app.py
