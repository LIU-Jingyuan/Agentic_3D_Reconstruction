# VIGA_agentic_3D

This repo aims to build an agentic 3D scene reconstruction workflow.
The main reference is *[VIGA](https://github.com/Fugtemypt123/VIGA)*.


### Environment
The repo is developed on Ubuntu 20.04 Python 3.10 with an RTX 3060 GPU.
For budget concern I used codex with Deepseek API.
```
sudo npm install -g @openai/codex@latest
pip install openai
```
Follow the *[Deepseek tutorial](https://api-docs.deepseek.com/zh-cn/quick_start/agent_integrations/codex/)*
create ~/.codex/models.json and ~/.codex/config.toml to switch the API into Deepseek.\
In addition, need to set DEEPSEEK_API_KEY to environment variable.\
In ~/.bashrc (if using IDE also need in ~/.profile):
```
export DEEPSEEK_API_KEY="[API KEY]"  <-- replace with the actual key
```
then source ~/.bashrc (source ~/.profile)


### Mental model
<img src="imgs/pipeline.png" alt="pipeline" width="800"/>


### Project structure
```
<root>/
├── main.py                 # agent coordination
├── agent/
│   ├── baseAgent.py
│   ├── generatorAgent.py
│   └── verifierAgent.py
├── blender/
│   ├── scene_code.py       # generated and updated by generatorAgent
│   └── render_scene.py     # wrapper for rendering scene into image
└── utils/
    └── image.py            # image processing helper
```