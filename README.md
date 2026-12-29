# Customer Churn Prediction for an Online Retailer

Predicting which customers of an online store will stop buying, so the store knows who to contact first.

**Tools:** Python (pandas, scikit-learn), MySQL, Power BI

## Key results

- **49.3%** of 4,317 recent customers did not buy again within about 90 days.
- **72%** of customers who had bought on only one day did not come back, compared with 42% of the others.
- The model was right for **70.2%** of customers it had never seen, compared with 65.7% for a simple rule.
- Two products make up about a third of all cancelled product value.

## Dashboard

### Overview
![Overview page: sales, churn rate and one-day buyers](overview.png)

### Customers at Risk
![Customers at Risk page: churn and spending by risk group, and who to contact first](customers_at_risk.png)

### Cancellations
![Cancellations page: top cancelled products and monthly cancelled value](cancellations.png)

## The problem

An online shop has no "cancel subscription" button, so churn has to be defined. I split the data at a cutoff date:

- **Before 10 September 2011:** used to describe each customer's behaviour
- **10 September to 9 December 2011:** used only to check whether they bought again

A customer has **churned** if they made no purchase after the cutoff. No information from after the cutoff is used as a model input, which avoids data leakage.

## How it works

1. **Clean** 1,067,371 sales rows in Python, leaving 797,815.
2. **Load** the cleaned data into MySQL.
3. **Build one row per customer** in SQL: recency, orders, net spending, usual gap between orders, and more.
4. **Train** logistic regression and random forest models, and compare them with a simple rule.
5. **Show** the results in a three-page Power BI dashboard.

## Model results

Tested on 1,080 customers the models had not seen:

| | Precision | Recall | Accuracy | AUC |
|---|---|---|---|---|
| Simple rule: no purchase in 90 days | 63.3% | 73.0% | 65.7% | 0.707 |
| **Logistic regression** | **68.2%** | **74.3%** | **70.2%** | **0.763** |
| Random forest | 69.2% | 73.7% | 70.8% | 0.760 |

I chose logistic regression because it performs about as well as random forest and is easier to explain. The improvement over the simple rule is modest, but it held in all 15 repeated tests.

## Recommendation

Contact customers with the highest **priority score** (churn risk x past spending), not simply those with the highest churn risk. High-risk customers had spent little: £0.37M in total, compared with £1.95M for the medium-risk group.

## A data problem I fixed

The top customer on the first priority list appeared to have spent £77,556. Their net spending was actually about zero, because almost everything had been cancelled. Subtracting cancellations moved them from 1st to 4,309th.

## Limitations

- Only one cutoff date was tested, just before Christmas. Results may differ at other times of year.
- The model shows patterns, not causes.
- Rows with no customer ID (about 23% of the data) could not be used.
- The data is from one UK store and is from 2009 to 2011.

## Files

| File | Purpose |
|---|---|
| `load_data.py` | Cleans the Excel data and loads it into MySQL |
| `features.sql` | First version of the customer table |
| `churn_label.sql` | Full customer table, including who churned |
| `model.py` | Trains and compares the models |
| `prepare_dashboard.py` | Creates the data files for Power BI |
| `run_sql.py` | Runs a `.sql` file and prints the result |
| `db.py` | Connects Python to MySQL |
| `churn_dashboard.pbix` | Power BI dashboard |
| `customers.csv`, `monthly_sales.csv`, `product_cancellations.csv` | Data files used by the dashboard |

## Run it yourself

You need Python 3 and MySQL 8.0.

1. Install the libraries: `pip install -r requirements.txt`
2. Download [Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) and put `online_retail_II.xlsx` in this folder.
3. Copy `.env.example` to a new file called `.env` and enter your MySQL login.
4. Run the scripts in order:

```
python load_data.py
python model.py
python prepare_dashboard.py
```

5. Open `churn_dashboard.pbix` in Power BI Desktop to view the dashboard. To refresh it with your own files, go to **Transform data > Edit parameters**, change `DataFolder` to the full path of the `dashboard_data` folder that the last script creates (ending with `\`), and click **Refresh**.

## Data source

Chen, D. *Online Retail II*. UCI Machine Learning Repository. https://archive.ics.uci.edu/dataset/502/online+retail+ii
