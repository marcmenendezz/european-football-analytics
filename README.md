# ⚽ Football Analytics: Europe's Top 5 Leagues

**Course:** Proyecto II: Integración y Preparación de Datos

**Degree:** Bachelor's Degree in Data Science - 2nd Year

**University:** Universitat Politècnica de València (UPV)

## 📖 Project Description

This project focuses on the integration, cleaning, and advanced analysis of football data from Europe's top five leagues (LaLiga, Premier League, Serie A, Bundesliga, and Ligue 1). Through data preparation techniques and unsupervised machine learning (clustering), the project aims to extract structured knowledge divided into three main analytical blocks: team playstyles, the home advantage phenomenon, and the relationship between player performance and salaries.

## 🎯 Analytical Objectives

### 1. Differentiation of Playstyles (Teams)

We analyzed 178 valid team observations across the 2024/25 and 2025/26 seasons to categorize them based on their tactical approach.

- **Dimensionality Integration:** Reduction of multiple variables into 5 key dimensions: possession, verticality, defense, risk, and tactical phase.
- **Clustering:** Implementation of K-means and hierarchical clustering (Ward's method) to identify 4 distinct playstyles: Dominant teams, Back-and-forth teams, Slow control teams, and Teams without prominence.

### 2. Home Advantage Analysis

An empirical study on the impact of playing at home using match results (PPG - Points Per Game) and actual performance metrics (xG - Expected Goals).

- **Pandemic Effect:** Statistical demonstration of how the absence of crowds during the COVID season (2020/21) halved the home advantage.
- **Differences by League & Competition:** Analysis revealing that higher attendance does not equal higher home advantage (e.g., LaLiga has a structurally higher home advantage than the Bundesliga despite lower average attendance). Additionally, the Conference League presents a higher home factor than the Champions League.
- **Style Shift:** Evaluation of how teams drop their tactical level and adopt more reactive profiles when playing away from home.

### 3. Player Performance, Salaries, and Roles

Analysis of individual performance normalized per 90 minutes played (filtering out players with fewer than 900 minutes).

- **Clustering by Real Positions:** Grouping outfield players into 4 statistical profiles: Center-backs, Midfielders/Full-backs, Strikers, and Creatives/Attacking Midfielders.
- **Salary Efficiency:** Crossing performance percentiles with salaries to detect market anomalies. We identified underpaid players (mostly young prospects averaging 24 years old in modest clubs) and overpaid players (veterans nearing the end of their careers, averaging 28 years old).
- **Out of Position:** Identification of players whose statistical profile does not match their nominal position (e.g., defensive midfielders whose stats perfectly match those of a center-back).

## 🛠️ Data Integration and Preparation Techniques

Given the context of the course, this work highlights the intensive application of data curation techniques:

- **Fuzzy String Matching:** Merging datasets from different sources by calculating the Jaro-Winkler similarity for player names, combined with a custom team name homogenization dictionary.
- 
- **Handling Missing Values (NAs):** Differentiated imputation strategies. We imputed "0" for the absence of specific actions (e.g., crosses from a center-back), and used team or league medians to impute missing salaries.
- 
- **Dimensionality & Redundancy Reduction:** Analysis of correlation matrices to discard highly correlated (redundant) variables prior to clustering, ensuring better-differentiated groups.
- 
- **Variable Standardization:** Data transformation using Z-score relative to the league and season to fairly compare observations from different contexts.

## 💻 Technologies Used

- **Language:** R.
- **Manipulation and Cleaning:** tidyverse, dplyr, tidyr, stringi, stringdist.
- **Modeling (Clustering):** cluster, factoextra, mclust.
- **Visualization:** ggplot2, corrplot, fmsb, patchwork.



