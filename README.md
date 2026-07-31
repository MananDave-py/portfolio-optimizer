# Portfolio Optimizer

Simple learning-friendly structure for the AI-powered Portfolio Optimizer.

## Basic Flow

```text
User
  -> Django
  -> FastAPI optimizer
  -> fetch_data.py
  -> process_data.py
  -> calculate.py
  -> FastAPI sends result back to Django
  -> Django saves/displays result
  -> AI folder can summarize the result later
  -> templates show output to the user
```

## Main Rule

AI does not calculate portfolio allocations or financial metrics.

The optimizer calculates the numbers. AI only explains the numbers after they already exist.

## Folders

```text
portfolio optimizer/
├── fastapi_optimizer/
│   ├── main.py
│   ├── fetch_data.py
│   ├── process_data.py
│   └── calculate.py
├── django_app/
│   ├── views.py
│   ├── models.py
│   ├── urls.py
│   ├── ai/
│   │   └── summarize.py
│   ├── templates/
│   │   └── index.html
│   └── static/
│       ├── css/
│       │   └── style.css
│       └── js/
│           └── main.js
├── data/
├── requirements.txt
└── README.md
```

In Django, `templates` means HTML files. CSS and JavaScript should stay in
`static`.
