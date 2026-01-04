import os
import logging
import random
import time
from typing import Optional
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from bs4 import BeautifulSoup
import pandas as pd
import numpy as np
import re


# Hits a particular URL and writes the CSV content to a local file within a local directory

x = 0

if x == 0:
    for i in range(4871, 4874):

        target_directory = '../Downloads/lapraptor/'
        filename = f'laps_{i}.csv'
        filepath = os.path.join(target_directory, filename)

        os.makedirs(target_directory, exist_ok=True)

        with open(filepath, 'wb') as f:
            f.write(requests.get(f"https://www.lapraptor.com/races/{i}/laps.csv?").content)

        if (i%10==0):
            print(f"Downloaded {i-4870} of 715 files.")

# Concatenate all CSV files into a single DataFrame and save as a new CSV file 

if x == 0:
    dfs_to_concat = []
    for i in range(4873, 4874):
        df = pd.read_csv(f"../Downloads/lapraptor/laps_{i}.csv", sep=",", on_bad_lines='skip')
        df["race_id"] = i
        dfs_to_concat.append(df)
        if (i%10==0):
            print(f"Concatted {i-4870} of 715 files.")
    final_df = pd.concat(dfs_to_concat, ignore_index=True)
    final_df.to_csv("../Downloads/lapraptor/all_laps.csv", index=False)


df = pd.read_csv("../Downloads/lapraptor/all_laps.csv", sep=",", on_bad_lines='skip', low_memory=False)

# No. laps since restart

df = df.sort_values(["driver_name", "lap_number"], ascending=True)
df = df.reset_index(drop=True)
laps_since_restart_array = []  # First lap always 0
laps_since_restart = 1
for race in df["race_id"].unique():
    race_df = df[df["race_id"] == race]
    for driver in race_df["driver_name"].unique():
        driver_df = race_df[race_df["driver_name"] == driver]
        if len(driver_df) < 1:
            print(f"Skipped {driver} who had {len(driver_df)} laps logged")
            continue
        driver_df.reset_index(drop=True, inplace=True)
        for i in range(len(driver_df)):
            try:
                if driver_df.loc[i, "statuses"] != 'green' and driver_df.loc[i + 1, "statuses"] == 'green':
                    laps_since_restart = 0
            except KeyError:
                pass
            if i == 0:
                laps_since_restart = 0
            laps_since_restart_array.append(laps_since_restart)
            laps_since_restart += 1
df["laps_since_restart"] = laps_since_restart_array

# Need to build a lap condition dataset

# Post incident indicator - build a caution table?
for i in range(4873, 4874):
    soup = BeautifulSoup(requests.get(f"https://www.lapraptor.com/races/{i}").content, "html.parser")
    incidents = soup.find_all("table", {"class": "table-sm"})
    incidents_lap_array = []
    incidents_cars_array = []
    for incident in (incidents[1].find_all("tr")[1:]):
        start = incident.find_all("td")[0].text.strip()
        cars = incident.find_all("td")[4].text.strip()
        matches = re.findall(r"\b\d{1,2}\b", cars)
        if(matches):
            for match in matches:
                incidents_lap_array.append(int(start))
                incidents_cars_array.append(int(match))
    incident_df = pd.DataFrame({"race_id": i, "lap": incidents_lap_array, "car": incidents_cars_array})
incident_df.to_csv("../Downloads/lapraptor/incidents.csv", index=False)

df=df.merge(incident_df, how="left", left_on=["race_id", "lap_number", "car_number"], right_on=["race_id", "lap", "car"], indicator=True)
df["_merge"] = df["_merge"].map({"both": 1, "left_only": 0})
df.sort_values(["race_id", "driver_name", "lap_number"], inplace=True)
df.reset_index(drop=True, inplace=True)
dfs_to_concat = []
for race in df["race_id"].unique():
    race_df=df[df["race_id"]==race]
    for driver in race_df["driver_name"].unique():
        driver_df = race_df[race_df["driver_name"]==driver]
        driver_df.insert(len(driver_df.columns), "total_incidents", driver_df["_merge"].cumsum())
        conditions = [driver_df["total_incidents"] == 0,
                      driver_df["total_incidents"] >= 1
            ]
        driver_df.insert(len(driver_df.columns), "post_incident", np.select(conditions, [0, 1], default=0))
        driver_df.insert(len(driver_df.columns), "laps_since_first_incident", driver_df["post_incident"].cumsum())
        for i in range(len(driver_df)):
            try:
                if driver_df.loc[i, "post_incident"] != 'green' and driver_df.loc[i + 1, "statuses"] == 'green':
                    laps_since_restart = 0
            except KeyError:
                pass
            if i == 0:
                laps_since_restart = 0
            laps_since_restart_array.append(laps_since_restart)
            laps_since_restart += 1


        dfs_to_concat.append(driver_df)
df = pd.concat(dfs_to_concat, ignore_index=True)
df.drop(columns=["lap", "car"], inplace=True)

# group by race and by driver

df.reset_index(drop=True, inplace=True)

# Speed distribution
speed_distribution_all = df.groupby(by=["race_id", "lap_number"]).agg(
    lap_speed_mean=("lap_speed", "mean"),
    lap_speed_std=("lap_speed", "std"),
    lap_speed_max=("lap_speed", "max"),
    lap_speed_min=("lap_speed", "min"),
    )
speed_distribution_team = df.groupby(by=["race_id", "lap_number", "team"]).agg(
    lap_speed_mean=("lap_speed", "mean"),
    lap_speed_std=("lap_speed", "std"),
    lap_speed_max=("lap_speed", "max"),
    lap_speed_min=("lap_speed", "min"),
    )
speed_distribution_manufacturer = df.groupby(by=["race_id", "lap_number", "manufacturer"]).agg(
    lap_speed_mean=("lap_speed", "mean"),
    lap_speed_std=("lap_speed", "std"),
    lap_speed_max=("lap_speed", "max"),
    lap_speed_min=("lap_speed", "min"),
    )
speed_distribution_all.reset_index(inplace=True)
speed_distribution_team.reset_index(inplace=True)
speed_distribution_manufacturer.reset_index(inplace=True)


df = df.merge(speed_distribution_all, how="left", on=["race_id", "lap_number"], suffixes=("", "_speed_distribution_all"))
df.reset_index(drop=True, inplace=True)
df = df.merge(speed_distribution_team, how="left", on=["race_id", "lap_number", "team"],  suffixes=("", "_speed_distribution_team"))
df.reset_index(drop=True, inplace=True)
df = df.merge(speed_distribution_manufacturer, how="left", on=["race_id", "lap_number", "manufacturer"], suffixes=("", "_speed_distribution_manufacturer"))
df.reset_index(drop=True, inplace=True)

# Pit Times

df_to_merge_for_pits_after = df[["race_id", "lap_number", "driver_name", "lap_time", "statuses"]].copy()
df_to_merge_for_pits_before = df[["race_id", "lap_number", "driver_name", "lap_time", "statuses"]].copy()
df_to_merge_for_pits_after["lap_number"] = df_to_merge_for_pits_after["lap_number"] + 1
df_to_merge_for_pits_before["lap_number"] = df_to_merge_for_pits_before["lap_number"] -1

df = df.merge(df_to_merge_for_pits_after, how="left", on=["race_id", "driver_name", "lap_number"], suffixes=("", "_after"))
df = df.merge(df_to_merge_for_pits_before, how="left", on=["race_id", "driver_name", "lap_number"], suffixes=("", "_before"))

df["pit_time_before"] = df["lap_time_before"] - df["lap_time"]
df["pit_time_after"] = df["lap_time"] - df["lap_time_after"]

df["pit_time"] = df["pit_time_before"] + df["pit_time_after"]

pit_conditions = [
                df["statuses"].str.contains("pit")
            ]

df.insert(len(df.columns), "pit_coefficent", np.select(pit_conditions, [1], default=0))
df["pit_time"] = df["pit_time"] * df["pit_coefficent"]

df["pit_time"].replace({0.0: np.nan, -0.0: np.nan}, inplace=True)

df.drop(labels=["lap_time_after","statuses_after","lap_time_before","statuses_before","pit_time_before","pit_time_after", "_merge"], axis=1, inplace=True)

print("Green Flag!")
print(df.head())
df.to_csv("../Downloads/lapraptor/all_laps_enhanced.csv", index=False)

# Positions gained on the lap?


# Writing to the DB



# Eventual SQL database design

# Drivers
# Tracks
# Manufacturers
# Teams
# Races
# Laps
# Seasons
# Cautions
# Experiments to try and pull together (Probably Views)
    # Stages
    # Runs
    # Pit Calls