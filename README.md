# Agentic 3D Reconstruction

This repo aims to build an agentic 3D scene reconstruction workflow.
The main reference is *[VIGA](https://github.com/Fugtemypt123/VIGA)*.\
<img src="imgs/cornell_box.gif" alt="pipeline" width="600"/>

### Environment
The repo is developed with Python 3.10 on Ubuntu 20.04 with an RTX 3060 GPU.\
The repo uses Blender as renderer and OpenAI API; add them to environment variable.
```
pip install openai pillow
```

To run the project with default image:
```
python main.py
```


### Project structure
<img src="imgs/pipeline.png" alt="pipeline" width="800"/>

```
<root>/
├── main.py                 # agents coordination
├── agents/
│   ├── baseAgent.py
│   ├── generatorAgent.py
│   └── verifierAgent.py
├── skills/
│   └── camera-matching/
│       └── SKILL.md        # camera guidance loaded on demand
├── utils/
│   ├── image.py            # image processing helper
└── └── render_scene.py     # wrapper for rendering scene into image
```