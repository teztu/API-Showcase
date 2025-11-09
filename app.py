from flask import Flask, render_template
import requests
import os
from dotenv import load_dotenv
from datetime import datetime, timedelta, timezone
import pdb

# Feel free to import additional libraries if you like

# DEBUGGING

"""
If you want to debug your app, one of the ways you can do that is to use:
import pdb; pdb.set_trace()
Add that line of code anywhere, and it will act as a breakpoint and halt
your application
"""
load_dotenv()

app = Flask(__name__, static_url_path="/static")


API_KEY = os.getenv("API_KEY", "")
if not API_KEY:
    raise RuntimeError("Feil/Mangler API_KEY i .env")
# Paste the API-key you have received as the value for "x-api-key"
headers = {
    "Content-Type": "application/json",
    "Accept": "application/hal+json",
    "x-api-key": API_KEY,
}
def get_date_range_last_year():
    """date range for 12 mnd"""
    now = datetime.now(timezone.utc)
    #matcher iso ifølge api -doc
    start_iso = (now - timedelta(days=365)).strftime("%Y-%m-%dT%H:%M:%SZ")
    end_iso = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    return start_iso, end_iso






# Index page
@app.route("/")
def index():
    return render_template("home.html")


@app.route("/assignment1")
def assignment1():
    start_iso, end_iso = get_date_range_last_year()
    """
    Calculate and present the average deal value for won deals the last year.
    """
    base_url = "https://appercase-testing.lime-crm.com/appercase/api/v1/"
    endpoint = "limeobject/deal/"
    params = {
        "dealstatus": "agreement",  # won deal
        "min-closeddate": start_iso,  # siste 12 mnd
        "max-closeddate": end_iso,
        "_limit": 50,  # behold 50, følg paging under
        "_sort": "-closeddate", #sorterer nyeste
    }
    url = f"{base_url}{endpoint}?" # Bruker params for å sende filtrene trygt ( dato inni url ga meg feilkoder, så flyttet param inn i kallet nede)
    response_deals = get_api_data(headers=headers, url=url, params=params) #requests URL-enkoder automatisk datoene

    """
    [YOUR CODE HERE]
    This is where you can do something with the data in 'response_deals' before you
    return it to the front end. You can also edit or add parameters in the params
    variable above.

    The html template you use to render your data has to exist inside the 
    templates-folder. See example below.
    """

    def avg_value_deal():
        total_value = 0
        number_won_deals = (len(response_deals))

        for deal in response_deals: #

            value = deal["value"] #henter valuen til deal
            if value is None: #ingen value, fortsett
                continue
            try:
                total_value = total_value + value
            except:
                pass

        return total_value / number_won_deals #gjennomshitt regning

    average_deals=avg_value_deal()

    if len(response_deals) > 0:
        return render_template("assignment1.html", deals=response_deals, average=average_deals)
    else:
        msg = "No deals found"
        return render_template("example.html", msg=msg)


@app.route("/assignment2")
def assignment2():
    start_iso, end_iso = get_date_range_last_year()
    base_url = "https://appercase-testing.lime-crm.com/appercase/api/v1/"
    endpoint = "limeobject/deal/"
    params = {
        "dealstatus": "agreement",  # agreement= won
        "min-closeddate": start_iso,  # siste 12 mnd
        "max-closeddate": end_iso,
        "_limit": 50,  # behold 50, følg paging under
        "_sort": "-closeddate",
    }
    url = f"{base_url}{endpoint}?"
    won_deals = get_api_data(headers=headers, url=url, params=params)
    """
    Calculate and present the number of won deals per month the last year.
    """

    def deals_per_month(deals): #deals her blir won_deals
        months = [
            "January", "February", "March", "April", "May", "June",
            "July", "August", "September", "October", "November", "December"
        ]

        #mnd starter med 0 deals
        month_deals = {month: 0 for month in months}

        for won_deal in deals: #for hver vunnet deal
            closed_deal = won_deal.get("closeddate") #finner datoen for når dealen ble gjort
            if not closed_deal: #hvis ikke true verdi
                continue
            try:
                # Counter deals per mnd
                month_number = int(closed_deal[5:7]) - 1 #iso format eks: "2025-09-19T00:00:00+02:00"
                month_name = months[month_number]
                month_deals[month_name] += 1 #Oppdater mnd med +1 count
            except (ValueError, IndexError):
                continue
        return month_deals

    deals_month = (deals_per_month(won_deals))
    total = sum(deals_month.values())
    labels = list(deals_month.keys())
    data = [deals_month[m] for m in labels]

    return render_template("assignment2.html", deals_month=deals_month, total=total, chart_labels=labels, chart_data=data)


@app.route("/assignment3")
def assignment3():
    start_iso, end_iso = get_date_range_last_year()
    base_url = "https://appercase-testing.lime-crm.com/appercase/api/v1/"
    endpoint = "limeobject/deal/"
    params = {
        "dealstatus": "agreement",  # agreement= won
        "min-closeddate": start_iso,  # siste 12 mnd
        "max-closeddate": end_iso,
        "_limit": 50,  # behold 50, følg paging under
        "_embed": "company",
        "_sort": "-closeddate",
    }
    url = f"{base_url}{endpoint}?"
    won_deals = get_api_data(headers=headers, url=url, params=params)
    """
    Calculate and present the total value of won deals per customer the last year.
    """

    def get_company_from_embed(deal_obj):

        embedded = deal_obj.get("_embedded", {}) #default value for tom dict hvis ikke finne objekt
        company_embedded = embedded.get("relation_company", {})
        company_id = company_embedded.get("_id") or deal_obj.get("company")
        company_name = company_embedded.get("name", "Unknown") #hvis ingen navn -> default blir unknown
        return company_id, company_name

    total_value_per_company = {}

    for deal_obj in won_deals:

        deal_value = deal_obj.get("value")
        if deal_value is None:
            continue

        # kunde
        company_id, company_name = get_company_from_embed(deal_obj)
        company_stats = total_value_per_company.setdefault(
            company_id, {"name": company_name, "total": 0.0}
        )
        company_stats["total"] += deal_value

    # Create a list to store company totals
    company_totals = []

    # Go through each company in the dictionary
    for company_data in total_value_per_company.values():
        company_info = {
            "customer": company_data["name"],
            "total_nok": int(company_data["total"])
        }
        company_totals.append(company_info)

    # Sort the list by total value (highest first)
    company_totals.sort(key=lambda row: row["total_nok"], reverse=True)

    # Calculate the total value across all companies
    total_value = sum(company["total_nok"] for company in company_totals)

    return render_template("assignment3.html", items=company_totals, total_value=total_value)


@app.route("/assignment4")
def assignment4():

    start_iso, end_iso = get_date_range_last_year()

    base_url = "https://appercase-testing.lime-crm.com/appercase/api/v1/"

    #companies
    company_url = f"{base_url}limeobject/company/"
    company_params = {"_limit": 50}
    all_companies = get_api_data(headers=headers, url=company_url, params=company_params)

    #hent alle won deals siste 12 mnd
    deal_url = f"{base_url}limeobject/deal/"
    deal_params_last_year = {
        "dealstatus": "agreement",
        "min-closeddate": start_iso,
        "max-closeddate": end_iso,
        "_limit": 50,
        "_sort": "-closeddate",
    }
    deals_last_year = get_api_data(headers=headers, url=deal_url, params=deal_params_last_year)

    #hent ut ALLE deals
    deal_params_all = {
        "dealstatus": "agreement",
        "_limit": 50,
        "_sort": "-closeddate",
    }
    all_won_deals = get_api_data(headers=headers, url=deal_url, params=deal_params_all)

    #tom dict som skal fylles av company regler
    company_status = {}
    companies_id = set() #unike companies only

    #finner company verdier fra limeobjektet company
    for company in all_companies:
        company_id = company.get("_id")
        company_name = company.get("name")
        companies_id.add(company_id)

        buyingstatus_obj = company.get("buyingstatus", {}) #tom dict hvis ingen limeobjekt
        current_status = buyingstatus_obj.get("key") if isinstance(buyingstatus_obj, dict) else None #retuner none for feil

        #assigner dict med key/value pairs
        company_status[company_id] = {
            "name": company_name,
            "status": current_status
        }

    #unike id som har deals 12mnd
    won_deals_id = set()
    for deal in deals_last_year:
        company_id = deal.get("company")
        if company_id:
            won_deals_id.add(company_id)

    #oversikt over companies som har hatt deals
    all_won_deals_id = set()
    for deal in all_won_deals:
        company_id = deal.get("company") #get id
        if company_id:
            all_won_deals_id.add(company_id)

    #regel for å finne aktive deals
    for company_id in won_deals_id:
        if company_id in company_status:
            company_status[company_id]["status"] = "active"

    #regel for å finne de som har kjøpt før, men ikke siste år = excustomer
    for company_id in (all_won_deals_id - won_deals_id): #tar ut delverdier av settet, og sitter igjen med id fra kunder som ikke lengre er aktive
        if company_id in company_status:
            company_status[company_id]["status"] = "excustomer"

    #gjør resten til prospect, men sjekker om de har notinterested som verdi fra før
    never_bought_ids = companies_id - all_won_deals_id
    for company_id in never_bought_ids:
        if company_id in company_status:
            if company_status[company_id]["status"] == "notinterested":
                company_status[company_id]["status"] = "notinterested"
            else:
                company_status[company_id]["status"] = "prospect"

    #formatering
    company_list = []
    for company_id, data in company_status.items():
        company_list.append({
            "name": data["name"],
            "status": data["status"]
        })

    #sortering
    company_list.sort(key=lambda x: x["name"] or "")

    #iterer lista av verdier, og teller opp
    status_counts = {}
    for company in company_list:
        status = company["status"]
        status_counts[status] = status_counts.get(status, 0) + 1

    return render_template("assignment4.html", companies=company_list, total=len(company_list), status_counts=status_counts)


# Example of function for REST API call to get data from Lime
def get_api_data(headers: dict, url: str, params) -> list:
    # Call to get first data page from the API
    res = requests.get(url=url, headers=headers, params=params)

    # Get limeobjects
    limeobjects = res.json().get("_embedded").get("limeobjects")

    # Check for more data pages and get thoose too
    nextpage = res.json().get("_links").get("next")
    while nextpage is not None:
        url = nextpage["href"]
        res = requests.get(url=url, headers=headers)

        limeobjects += res.json().get("_embedded").get("limeobjects")
        nextpage = res.json().get("_links").get("next")

    return limeobjects


if __name__ == "__main__":
    app.secret_key = "somethingsecret"
    app.run(debug=True)


