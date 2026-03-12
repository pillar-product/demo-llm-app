## Install

### Option 1: Using Poetry (Recommended)

#### Install Poetry if you haven't already
```bash
curl -sSL https://install.python-poetry.org | python3 -
```

#### Install dependencies
```bash
poetry install
```

#### Activate the Poetry shell
```bash
poetry shell
```

### Option 2: Using pip (Legacy)

#### Create a virtual environment and activate it
```bash
python -m venv venv # create the virtual environment
source venv/bin/activate # activate the virtual environment
```

#### Install the streamlit application dependencies
```bash
pip install -r requirements.txt
```

#### Download and install the pillar sdk
1. Go to your projects root folder
2. `git clone git@github.com:pillar-security/pillar-sdk.git`
3. `cd pillar-sdk`
4. `pip install -e . # make sure you have the virtual environment activated!` 

#### Fill in credentials
1. Go back to the `demo-llm-app` folder
2. Copy the `.streamlit/secrets.toml.template` file to `.streamlit/secrets.toml`
3. Replace the value of the password to something that you can use locally
4. Copy the `.env.template` file to be `.env`
5. Replace the value of the `OPENAI_API_KEY` to be the openai API key.
6. Create a pillar application, replace `APP_ID` and `API_KEY` 

## Run

### Using Poetry
```bash
poetry run streamlit run Home.py
```

### Using pip/venv
```bash
streamlit run Home.py
```

## Demo attacks
The demo attacks are hosted on static.pillarseclabs.com which is a public S3 bucket.
see the [static.pillarseclabs.com](https://github.com/pillar-security/static.pillarseclabs.com) repo.

## Deployment
environment variables and secrets are managed through the github project like in cloud dashboard and analyzer.
Other than that, the demo app is automatically deployed to AWS on pushing to staging and main branches.
Note that sometimes the AWS service says it's not healthy even though it's fine.