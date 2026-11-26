# Workforce Operations Dashboard

A Flask portfolio project inspired by my work in real-time workforce operations. The dashboard uses fictional staffing data to show how recorded hours are distributed across agent statuses and departments.

## Demo Preview

![Workforce dashboard showing staffing metrics and time distribution](dashboard-demo.png)

## What you can do

- Filter reports by department, date, agent, and status.
- Review staffing totals, time distribution, and individual activity records.
- Load fictional sample data, import a staffing CSV, and export filtered records.

## Run locally

Open a terminal in the project folder with your Python virtual environment activated:

```bash
python -m pip install -r requirements.txt
python -m flask --app app run
```

Open http://127.0.0.1:5000 in your browser and select **Use Sample Data**.