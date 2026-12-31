# ALIP – AgriLink Intelligence Platform
## Complete Project Documentation

> **Version of 30 December 2026, corrected to match the finished system.** Section 14 lists what changed from the original design, and Section 18 gives the measured results. On 31 December 2026 the claims were compared with other products and studies, and corrected (Sections 2.1, 12.3, 15 and 16).

> **Project focus:** An AI-based agricultural decision-support platform connecting farm-level intelligence with agricultural market coordination.
>
> **Coverage:** Project idea, background, problem statement, objectives, architecture, methodology, modules, algorithms, technology stack, database design, workflows, scope, limitations, and project-viva explanation.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Background and Motivation](#2-background-and-motivation)
3. [Problem Statement](#3-problem-statement)
4. [Project Objectives](#4-project-objectives)
5. [Overall System Concept](#5-overall-system-concept)
6. [System Architecture](#6-system-architecture)
7. [Detailed Explanation of the Seven Modules](#7-detailed-explanation-of-the-seven-modules)
   - [Module 1: Authentication and User Management](#module-1-authentication-and-user-management)
   - [Module 2: Crop Recommendation System](#module-2-crop-recommendation-system)
   - [Module 3: Plant Disease Detection](#module-3-plant-disease-detection)
   - [Module 4: Weather Advisory](#module-4-weather-advisory--farm-intelligence-dashboard)
   - [Module 5: Market Operations](#module-5-market-operations--listings-and-regional-supply)
   - [Module 6: Notifications](#module-6-notification-system)
   - [Module 7: Demand Analysis Intelligence Engine](#module-7-demand-analysis-intelligence-engine)
8. [Complete Project Methodology](#8-complete-project-methodology)
9. [Technology Stack](#9-technology-stack)
10. [Database Design](#10-database-design)
11. [Algorithms Used Across ALIP](#11-algorithms-used-across-alip)
12. [Scope and Significance](#12-scope-and-significance)
13. [Technical Limitations and Improvement Areas](#13-technical-limitations-and-improvement-areas)
14. [Differences From the Original Design](#14-differences-from-the-original-design)
15. [Project Explanation for Presentation or Viva](#15-project-explanation-for-presentation-or-viva)
16. [What Makes ALIP Different](#16-what-makes-alip-different)
17. [Project Revision Checklist](#17-project-revision-checklist)
18. [Final Results](#18-final-results)

---

# 1. Project Overview

**ALIP (AgriLink Intelligence Platform)** is a decision-support web app for farmers and agricultural brokers. It is a working student project. No farmer, broker or agriculture expert has tried it yet.

It combines **crop recommendation, leaf photo checks, weather advice, crop listings and a comparison of markets** in one system. Two parts use machine learning on real data (crops and leaves). Most of the others are rules, statistics and formulas.

ALIP is not just a crop recommendation application. It covers two major areas of agriculture:

1. **Farm-level intelligence:** Helping farmers decide what to grow, identify crop diseases, and determine when to perform agricultural activities.
2. **Market-level intelligence:** Helping farmers and brokers see crop listings and regional supply on ALIP, and compare places where a crop could be sent. The need of each place is an estimate.

The project is designed around two main user roles: farmers and brokers. Each role has a separate dashboard and role-specific functionality, while both dashboards communicate with shared backend services and agricultural data.

## 1.1 Core idea

ALIP attempts to connect agricultural production with agricultural distribution. It supports a farmer during crop selection and cultivation, then supports the farmer-broker market workflow after the crop is harvested.

The platform integrates:

- Crop recommendation based on soil, weather, and season.
- Plant disease identification from leaf images.
- Weather-driven agricultural operation advice.
- Crop listings and regional supply monitoring.
- Broker-oriented demand analysis and redistribution decisions.
- Notifications and shipment tracking support.

---

# 2. Background and Motivation

Agriculture has two closely connected stages:

- **Production:** Selecting crops, growing them, monitoring plant health, and managing environmental conditions.
- **Distribution:** Selling harvested crops, understanding market requirements, managing supply, and transporting produce to different regions.

Traditional agricultural systems often handle these stages separately.

For example, a farmer may need to answer the following questions during cultivation:

1. Which crops are suitable for the region's soil and climate?
2. Is the plant affected by a disease, and how should it be treated?
3. When should spraying, irrigation, and harvesting be performed?

After harvesting, a different problem appears. The farmer or broker may discover that the local market already has excess supply, while another region has a shortage. This can result in oversupply in one area, shortages in another, price pressure, and avoidable post-harvest losses.

ALIP attempts to address both sides through one integrated platform.

## 2.1 Research gap

Most parts of ALIP already exist elsewhere, also in combination:

| Existing work | What it already does |
|---|---|
| [Bharat-VISTAAR](https://www.impriindia.com/insights/policy-update/bharat-vistaar-multilingual-ai/) (government, 2026) | Crop, weather, price, pest and soil help by phone, web and app |
| Plantix (company app) | Plant diseases from photos |
| [Kisan AI](https://arxiv.org/html/2605.00133) (preprint, 2026) | Crop advice, leaf disease, price forecasts and weather alerts in one system, with the same crop dataset as ALIP |
| [smart-mandi-selection](https://github.com/devanshrahatal/smart-mandi-selection) (student project, 2026) | Ranks markets by price after transport and spoilage, with crop lots and bids |

So "everything in one platform" is **not** the research gap. ALIP's less common part is the broker side: farmer listings, a comparison of markets by several factors, and shipments in one workflow. A limited search found no system with the same mix. That does not prove that there is none.

The open question behind it is: **does such market advice earn a broker more than a simple rule, such as "highest price minus transport"?** We found few public tools that show this with evidence. We tested this on past onion prices: ALIP's own ranking with seven weights lost to the simple rule "most money left after all costs". ALIP now uses that rule. See [the results](PRICE_TEST_RESULTS.md).

---

# 3. Problem Statement

The current agricultural ecosystem has several fragmented challenges that affect both farmers and brokers.

| Problem | Consequence |
|---|---|
| Lack of intelligent crop selection | Unsuitable crop cultivation and reduced productivity |
| Delayed disease identification | Crop damage and potential yield loss |
| Lack of actionable weather information | Incorrect timing of farming activities |
| Fragmented market information | Poor supply and demand coordination |
| Brokers compare distant markets without a simple tool | Crops may go to a full or badly paying market |

Farmers may lack access to decision-support systems for early disease identification and environmentally suitable crop selection. Brokers may lack digital tools to analyze demand and coordinate supply between regions. Some areas may experience oversupply while other areas experience shortages.

The part that ALIP looks at most closely is the broker's question: where should a crop that spoils quickly be sent? How often brokers really have this problem was not studied. Interviews with brokers are still to be done.

---

# 4. Project Objectives

The main aim is to build one web app that supports the decisions of both farmers and brokers.

Specific objectives:

1. Develop a unified agricultural platform with farmer and broker dashboards.
2. Implement deep-learning-based plant disease detection.
3. Recommend suitable crops using soil, weather, and seasonal information.
4. Provide actionable weather-based farming guidance.
5. Enable crop listings and regional supply monitoring.
6. Develop an intelligent demand-analysis system for brokers.
7. Support market coordination and potential redistribution of excess produce.
8. Support decisions that could avoid losses. Whether ALIP reduces losses or raises incomes was not measured.

---

# 5. Overall System Concept

ALIP has two primary user roles.

## 5.1 Farmer Dashboard

Designed for agricultural production and crop management.

Main responsibilities:

- Crop recommendations.
- Disease identification.
- Weather advisory.
- Creating crop listings.
- Receiving agricultural and market notifications.

## 5.2 Broker Dashboard

Designed for agricultural market coordination and distribution.

Main responsibilities:

- Viewing farmer listings.
- Monitoring regional crop supply.
- Analyzing demand.
- Identifying alternative markets.
- Calculating transportation costs.
- Evaluating broker reliability.
- Coordinating shipments.
- Viewing relevant market notifications.

## 5.3 How the farmer and broker sides interact

Consider a simplified example:

1. A farmer uses the crop recommendation engine to identify a suitable crop.
2. During cultivation, the farmer uses disease detection and weather advisory.
3. After harvesting, the farmer creates a listing containing crop type, quantity, price, and location.
4. The listing becomes available to brokers.
5. A broker monitors regional availability and uses the demand intelligence engine.
6. ALIP evaluates possible destination markets for excess supply.
7. The broker considers demand, transportation costs, weather risk, storage, and other factors.
8. The broker can initiate and track a shipment.

This is the central idea of ALIP: connecting decisions made during cultivation with decisions made during agricultural distribution.

---

# 6. System Architecture

The architecture follows a modular, layered client-server design. It can be understood through four main layers:

1. User Interface Layer.
2. Backend Service Layer.
3. AI and Analytics Layer.
4. Data Layer.

External services, including weather and generative AI APIs, integrate with the backend and analytics components.

## 6.1 High-level architecture diagram

```mermaid
flowchart TB
    U[Users]
    F[Farmer]
    B[Broker]
    U --> F
    U --> B

    subgraph UI[User Interface Layer]
      FD[Farmer Dashboard\nReact]
      BD[Broker Dashboard\nReact]
    end

    F --> FD
    B --> BD

    subgraph BE[Backend Service Layer]
      API[FastAPI API Layer]
      AUTH[Authentication and User Service]
      CROP[Crop Service]
      DISEASE[Disease Service]
      WEATHER[Weather Service]
      MARKET[Market Service]
      DEMAND[Demand Analysis Services]
      NOTIFY[Notification Service]
      SHIP[Shipment Services]
      API --> AUTH
      API --> CROP
      API --> DISEASE
      API --> WEATHER
      API --> MARKET
      API --> DEMAND
      API --> NOTIFY
      API --> SHIP
    end

    FD --> API
    BD --> API

    subgraph AI[AI and Analytics Layer]
      RF[Random Forest]
      CNN[EfficientNet-B0 CNN]
      RULES[Weather Decision Engine]
      GBR[Gradient Boosting Regressor]
      STATS[Statistical and Economic Models]
      RANKING[Market ranking by money left after costs]
    end

    CROP --> RF
    DISEASE --> CNN
    WEATHER --> RULES
    DEMAND --> GBR
    DEMAND --> STATS
    DEMAND --> RANKING

    subgraph DATA[Data Layer]
      DB[(MongoDB Atlas)]
      SOIL[Regional Soil and Seasonal Data]
      MODELS[Trained Model Files]
      HISTORY[Supply and Shipment History]
    end

    AUTH --> DB
    MARKET --> DB
    NOTIFY --> DB
    SHIP --> DB
    DEMAND --> DB
    CROP --> SOIL
    AI --> MODELS
    DEMAND --> HISTORY

    OWM[OpenWeatherMap API]
    GEMINI[Google Gemini API]
    WEATHER <--> OWM
    DISEASE <--> OWM
    DISEASE <--> GEMINI
    DEMAND <--> OWM
```

*This is a conceptual reconstruction of the documented ALIP architecture. Arrows represent the main request and data flow, not every individual connection.*

## 6.2 User Interface Layer

**Technologies:** React 19 and React Router 7.

The frontend provides separate interfaces for farmers and brokers.

Responsibilities:

- User registration and login interfaces.
- Role-specific dashboards.
- Forms for crop recommendations and listings.
- Image uploads and camera-based disease detection.
- Weather dashboards and visualizations.
- Regional supply and market-analysis views.
- Notifications and shipment information.

The interface uses component-based development, its own CSS for one shared look, Recharts for data visualization, Framer Motion for animations, and Lucide React icons. Farmers get a menu within reach of the thumb and answers before numbers. Brokers get more numbers side by side. Animations only show what is happening or what has changed. [UI_PLAN.md](UI_PLAN.md) describes every screen and animation.

React Router provides navigation and protected routes. A user's role determines which dashboard and functionality they can access.

**Why separate dashboards?** A farmer needs information about cultivation, while a broker needs information about supply, demand, transportation, and market opportunities. Combining everything into one interface would create unnecessary complexity.

## 6.3 Backend Service Layer

**Technology:** Python FastAPI.

This layer acts as the communication and business-logic center of ALIP.

Responsibilities:

- Receiving frontend requests.
- Authenticating users.
- Checking user permissions.
- Validating incoming information.
- Calling the relevant AI or analytics services.
- Interacting with MongoDB.
- Integrating external APIs.
- Returning processed results to the frontend.

The backend is divided into independent services. For example, when a user uploads a leaf image, the backend sends it to the disease detection service rather than mixing disease-classification logic into authentication or market services.

This separation makes the application easier to maintain and expand.

## 6.4 AI and Analytics Layer

This is the intelligence layer of the project. Different problems require different computational techniques.

| Problem | Technique |
|---|---|
| Crop selection | Random Forest classification |
| Plant disease | EfficientNet-B0 convolutional neural network |
| Weather-based operations | Rule-based decision engine |
| Estimated need of a region | Gradient Boosting regression |
| Supply anomaly detection | Z-score statistical analysis |
| Urgency determination | Composite scoring |
| Price projection | Polynomial decay model |
| Broker reliability | Bayesian adjustment |
| Market destination ranking | Money left after all costs |

ALIP does not use deep learning for every problem. For example, weather-operation safety is handled through agricultural decision rules, while market destination ranking subtracts all costs from the sale. These approaches are intended to be more interpretable for their respective tasks.

## 6.5 Data Layer

**Technology:** MongoDB Atlas using the asynchronous Motor driver.

The database maintains:

- User accounts.
- Storage space of brokers.
- Disease scans.
- Crop marketplace listings.
- Market alerts.
- Historical supply records.
- Shipment records.
- Broker ratings, saved with their shipment.

Additional knowledge and model data includes:

- Regional soil profiles.
- Regional coordinates.
- Crop recommendation training data.
- Plant disease training data.
- Seasonal crop information.
- Trained model weights.

## 6.6 External Service Integration

### OpenWeatherMap

Provides current weather conditions and a five-day forecast at three-hour intervals.

Used in:

- Crop recommendations.
- Weather advisory.
- Disease-risk context.
- Shipment route weather evaluation.

### Google Gemini API

Used to transform structured agricultural information into contextual natural-language advice.

For example, the disease module provides the disease, its signs and the prevention, and Gemini rewords them as a short explanation.

Gemini is an enhancement layer, not the underlying disease-classification model.

---

# 7. Detailed Explanation of the Seven Modules

## Module 1: Authentication and User Management

**Category:** Foundation module.

### Purpose

Provide secure access to the application and distinguish between farmers and brokers.

### Problem

Farmers and brokers require different dashboards and operations. Their account information and permissions must be maintained separately.

### Methods and techniques

- Password hashing with bcrypt through Passlib.
- JWT-based authentication.
- Role-based access control.
- MongoDB for persistent user information.
- JSON files instead of MongoDB for development, only if `STORAGE_MODE=local` is set.

### Workflow

1. User registers with name, email, password, location, and account type.
2. The password is hashed before being stored.
3. User information is stored in the `users` collection.
4. During login, credentials are verified.
5. The backend generates a JWT.
6. The frontend uses the token for protected requests.
7. The user's role determines the appropriate dashboard and permissions.

Broker profiles can additionally contain storage capacity information, including cold storage, dry storage, and open-yard storage.

### Importance

This module provides the foundation for all other modules. Without authentication and role separation, the application cannot reliably distinguish the farmer's operations from the broker's operations.

---

## Module 2: Crop Recommendation System

**Category:** Machine Learning.

### Purpose

Recommend suitable crops based on geographical location, soil characteristics, and environmental conditions.

### Problem

Farmers may select crops based on traditional knowledge without considering whether the current soil and environmental conditions are suitable. Growing an unsuitable crop can result in poor productivity and financial losses.

### Proposed solution

ALIP uses a **Random Forest Classifier** to analyze soil and environmental information and predict suitable crops.

### Input parameters

The model uses seven features.

| Input | Meaning | Source |
|---|---|---|
| Nitrogen (N) | Nitrogen availability | Regional soil database |
| Phosphorus (P) | Phosphorus availability | Regional soil database |
| Potassium (K) | Potassium availability | Regional soil database |
| Temperature | Current temperature | Weather API |
| Humidity | Current humidity | Weather API |
| pH | Soil acidity/alkalinity | Regional soil database |
| Rainfall | Seasonal rainfall | Estimate for the climate zone and season |

### Algorithm: Random Forest Classifier

Random Forest is an ensemble learning algorithm that combines multiple decision trees. Each tree produces a prediction, and the model combines those predictions to determine the final crop recommendation.

Documented configuration:

| Parameter | Value |
|---|---:|
| Number of trees (`n_estimators`) | 100 |
| Maximum depth (`max_depth`) | 10 |
| Random state | 42 |
| Training split | 80% |
| Testing split | 20% |

### Why Random Forest?

- Handles numerical and categorical input features.
- Combines predictions from multiple trees.
- Can generate probability-based rankings.
- Generally works well without feature scaling.
- Captures interactions between environmental variables.

### Dataset

The documented training dataset is `Crop_recommendation.csv`.

- 2,200 samples.
- Seven input features.
- 22 crop classes.

The crop categories include rice, maize, chickpea, kidney beans, pigeon peas, moth beans, mung bean, black gram, lentil, pomegranate, banana, mango, grapes, watermelon, muskmelon, apple, orange, papaya, coconut, cotton, jute, and coffee.

### Complete workflow

```mermaid
flowchart TD
    A[User enters location and season]
    A --> B[Retrieve regional soil data]
    A --> C[Fetch current weather]
    A --> D[Retrieve seasonal rainfall]
    B --> E[Build seven-feature input vector]
    C --> E
    D --> E
    E --> F[Random Forest Classifier]
    F --> G[Rank crop probabilities]
    G --> H[Return top three crop recommendations]
```

The system:

1. Receives the user's location and season, such as Kharif, Rabi, or Zaid.
2. Fetches live temperature and humidity from OpenWeatherMap.
3. Looks up soil NPK and pH from the regional database.
4. Retrieves seasonal rainfall information.
5. Creates a seven-feature input vector.
6. Passes the input to the Random Forest model.
7. Returns the top three crop recommendations using `predict_proba`.

### Output

Soil and rainfall values by location are estimates without a recorded source. The farmer can enter soil test values instead, which is better.

The user receives the top three recommended crops, ranked using the model's prediction probabilities. Each recommendation includes the crop name, confidence percentage, and growing description.

**Important distinction:** The reported confidence is the model's prediction probability, not a guarantee that the crop will achieve that percentage of agricultural success.

---

## Module 3: Plant Disease Detection

**Category:** Deep Learning / Computer Vision.

### Purpose

Identify plant diseases by analyzing leaf images.

### Problem

Several plant diseases have visually similar symptoms. Farmers may incorrectly identify a disease or detect it too late, delaying treatment.

### Current status

A new model was trained and tested on 31 December 2026. On field photos, 68.4% of the app's answers were right. That is just below the project's own target of 70%, so the app says "This may be…" for every result and never names a chemical product. Section 18.2 has all results.

### Proposed solution

ALIP uses **EfficientNet-B0**, a lightweight convolutional neural network, through transfer learning.

### Why EfficientNet-B0?

EfficientNet-B0 is designed to achieve efficient image classification with relatively low computational requirements.

It uses:

- Depthwise separable convolutions.
- Inverted residual blocks.
- Squeeze-and-excitation blocks, which weight the image channels.
- Depth, width and image size scaled together.

These techniques reduce computational requirements compared with heavier convolutional architectures.

### Model configuration

| Parameter | Configuration |
|---|---|
| Architecture | EfficientNet-B0 |
| Input image size | 224 × 224 |
| Input channels | 3 (RGB) |
| Output classes | 20: 19 leaf classes and one for other pictures |
| Framework | PyTorch |
| Image processing | Torchvision and Pillow |
| Inference | CPU-compatible |

### Dataset

- **PlantVillage:** single leaves on a plain background, photographed in a laboratory.
- **PlantDoc** (Singh and others, 2020, CC BY 4.0): photos from fields and the web.

Photos of the same leaf, and photos that look the same, are never in both training and test.

### Image preprocessing methodology

1. Image acquisition through upload or camera.
2. Resize to 224 × 224 pixels.
3. Conversion into a tensor.
4. Normalization using the expected ImageNet mean and standard deviation.
5. Forward propagation through EfficientNet-B0.

The documented normalization values are:

- Mean: `[0.485, 0.456, 0.406]`
- Standard deviation: `[0.229, 0.224, 0.225]`

### Supported classes

| Crop | Classes |
|---|---|
| Tomato | Healthy, bacterial spot, early blight, late blight, leaf mold, mosaic virus, Septoria leaf spot, spider mites, target spot, yellow leaf curl virus |
| Potato | Healthy, early blight, late blight |
| Corn | Healthy, common rust, Cercospora leaf spot, northern leaf blight |
| Pepper | Healthy, bacterial spot |
| Other picture | One class, so that unrelated pictures can be refused |

### Classification methodology

The model produces scores for each supported class. The softmax function converts the output logits into a probability distribution:

\[
P(y_i)=\frac{e^{z_i}}{\sum_j e^{z_j}}
\]

The farmer first chooses the crop. Only the classes of that crop are then compared. The app gives no answer if the photo fits another crop or plant better, or if the probability is low.

### Treatment and prevention

After predicting the disease, the system shows information from its advice table:

- Disease name, and how sure the app is.
- Signs that the farmer can check, also for similar diseases.
- What to do now, and how soon to ask an expert.
- Preventive measures.
- The number of the Kisan Call Centre.

The table also has products from India's official list, with a safety list. They are shown only for "likely" results, which are switched off at present. No agriculture expert has checked the advice yet.

### Gemini AI enhancement

There is also a generative AI component:

1. The system identifies the disease using EfficientNet-B0.
2. The system retrieves weather information for that location.
3. The signs and prevention from ALIP's own advice table are sent to Gemini.
4. Gemini rewords them as a short explanation. Text with medicines, numbers, temperatures or seasons is rejected, because in a test Gemini wrongly said that late blight likes warm weather.

**Important architectural distinction:** EfficientNet-B0 identifies the disease. Gemini only rewords the explanation. It never adds advice.

### Why is the model suitable?

It offers comparatively lightweight inference, making it a reasonable choice for applications where computational resources are limited. The saved methodology states that ordinary inference is CPU-compatible and does not require a GPU.

---

## Module 4: Weather Advisory – Farm Intelligence Dashboard

**Category:** Weather intelligence and decision support.

### Purpose

Translate weather conditions into practical farming decisions.

### Problem

Weather applications provide temperature, humidity, wind speed, and rainfall information. However, a farmer needs to know what those values mean for agricultural activities.

Examples:

- Is it suitable to spray pesticides?
- Should irrigation be performed?
- Is it safe to apply fertilizer?
- Is harvesting advisable?
- Are environmental conditions creating additional crop risks?

ALIP converts meteorological data into operation-specific recommendations.

### Data sources

OpenWeatherMap provides:

- Current temperature.
- Humidity.
- Wind speed.
- Rainfall.
- Weather conditions.
- Five-day forecasts at three-hour intervals.

### Methodology

This module primarily uses a **rule-based decision engine**, rather than relying on a single trained ML model. It combines weather conditions with predefined agricultural rules.

### A. Farm Health Score

The project generates a weighted score from 0–100.

\[
\text{Farm Score}=\sum_{i=1}^{n} w_i s_i
\]

Where:

- \(w_i\) = weight assigned to a factor.
- \(s_i\) = normalized score of that factor.

Documented weights:

| Factor | Weight | Documented scoring logic |
|---|---:|---|
| Temperature suitability | 20% | Full score in the 20–32°C range; linear decay outside |
| Humidity | 20% | Full score in the 40–70% range; penalizes extremes |
| Wind | 15% | Full score below 5 km/h; zero above 25 km/h |
| Rainfall | 20% | Full score at 0 mm; decreases with rain |
| Environmental risk | 15% | Based on combined stress factors |
| Field conditions | 10% | Soil moisture and evapotranspiration |
| **Total** | **100%** | |

### B. Agricultural operation decision engine

The system evaluates five main activities.

| Operation | Unsafe condition | Warning condition | Safe condition |
|---|---|---|---|
| Spraying | Wind > 15 km/h, rain > 0, or humidity > 90% | Wind 10–15 km/h or humidity 80–90% | Otherwise |
| Irrigation | Rainfall > 5 mm today | Rain expected tomorrow | No rain expected |
| Fertilizer | Rain expected within 24 hours | Humidity > 85% | Otherwise |
| Harvesting | Rain today or humidity > 85% | Rain expected in two days | Otherwise |
| Field work | Heavy rain, temperature > 42°C, or temperature < 5°C | Moderate rain | Otherwise |

Heavy rain means 10 mm today and moderate rain 2 mm. Spraying is also unsafe if rain is expected in the next three hours. These three values are project choices.

These are the thresholds recorded in the methodology document. They should be validated for crop, location, and local agricultural practice before being treated as universal recommendations.

### C. Environmental risk assessment

The system evaluates risks such as:

- Excessive heat.
- Low temperatures.
- Excessive humidity.
- Rainfall and waterlogging conditions.
- Wind-related operational problems.

### D. Time-based planning

The system organizes recommendations into:

- Morning.
- Afternoon.
- Evening.

This is useful because farmers plan their operations around time periods rather than continuously checking hourly weather data.

### E. AI-generated insights

The insights come from fixed rules. Gemini may reword them, but it cannot change a safety result.

The project also uses contextual AI-generated insights to explain relationships between weather and crop risks. For example, high humidity combined with certain weather conditions can create favorable circumstances for fungal disease development. The system can communicate this as a practical warning rather than displaying humidity as an isolated number.

### Output

The Farm Intelligence Dashboard includes:

- Overall farm score.
- Weather charts.
- Operation safety classifications.
- Environmental alerts.
- Disease-risk insights.
- Agricultural activity planning.

---

## Module 5: Market Operations – Listings and Regional Supply

**Category:** Marketplace and supply coordination.

### Purpose

Connect farmers who have harvested crops with brokers who are searching for available agricultural produce.

### Problem

Farmers may not have information about available buyers and competing regional supply. Brokers may find it difficult to understand where specific crops are available and in what quantities.

### Proposed solution

ALIP implements a marketplace with crop listings and regional supply monitoring.

### A. Crop listing

Farmers create listings containing:

| Field | Description |
|---|---|
| Crop name | Type of crop |
| Quantity | Available quantity |
| Price | Expected price |
| Location | Region of availability, chosen from a list |

These listings are saved in the MongoDB `market_data` collection.

A listing closes after 7, 30 or 90 days, depending on how quickly the crop spoils. A broker can send a request with a price, and the farmer accepts or rejects it. Phone numbers are shown only after acceptance.

### B. Broker listing discovery

Brokers can:

- View available listings.
- Filter by crop.
- Filter by region.
- Identify available quantities.
- Explore potential supply sources.

### C. Regional supply monitoring

The system aggregates crop availability by region.

Illustrative example only:

| Region | Tomato supply |
|---|---:|
| Region A | 12,000 kg |
| Region B | 7,000 kg |
| Region C | 2,000 kg |

The system contains 51 regions with coordinates and associated geographic information.

### D. Geographical distance calculation

ALIP uses the Haversine formula to calculate the distance between two geographical coordinates.

\[
 d=2r\arcsin\left(\sqrt{\sin^2\left(\frac{\Delta\phi}{2}\right)+\cos\phi_1\cos\phi_2\sin^2\left(\frac{\Delta\lambda}{2}\right)}\right)
\]

Where:

- \(d\) = distance between locations.
- \(r\) = Earth's radius, approximately 6371 km.
- \(\phi\) = latitude.
- \(\lambda\) = longitude.

This is important because market destination selection should consider geographical distance and transportation costs, not just demand.

### E. Basic demand analysis

The original market-operations module uses predefined demand thresholds.

- If a crop's available regional supply exceeds its predefined threshold, the system identifies potential oversupply.
- If supply falls below the threshold, it identifies potential undersupply.

This provides a basic level of market intelligence.

**Important distinction:** This basic threshold mechanism is separate from the estimated need of a region in Module 7.

---

## Module 6: Notification System

**Category:** Communication and alerts.

### Purpose

Communicate relevant system events to farmers and brokers.

### What triggers notifications?

- Unusual supply in a region, compared with its own last 30 days.
- Requests, answers and changes for a listing.
- Shipment steps and ratings.
- Dangerous weather at the farmer's place.

### Methodology

1. Backend services generate notifications based on relevant events.
2. Notifications are saved in MongoDB.
3. The frontend checks for new notifications every 30 seconds while the page is visible.
4. Notifications are displayed in a centralized notification interface.

The documented design uses persistent notification history and frontend polling.

**Important distinction:** The methodology describes event-generated alerts with polling, not a WebSocket-based live messaging system.

---

## Module 7: Demand Analysis Intelligence Engine

**Category:** Advanced machine learning, statistical, economic, and decision-support engine.

This is arguably the most technically elaborate part of ALIP. The first six modules provide the basic platform functionality. Module 7 compares places where a crop could be sent. Its inputs are partly estimates. It ranks by the money left after all costs, because this rule earned more than our earlier ranking with seven weights in a [test on past onion prices](PRICE_TEST_RESULTS.md).

### 7.1 The problem being solved

Consider the following situation:

A broker has 5,000 kg of tomatoes. The local market has excess supply, the price is decreasing, and the tomatoes are perishable. Another market 150 km away may have a shortage.

The broker needs to answer:

1. Where should the tomatoes be transported?
2. How much quantity should be sent?
3. How urgent is the decision?
4. How much will transportation cost?
5. Is the destination market actually profitable?
6. Is weather likely to affect transportation?
7. Is the receiving broker reliable?
8. How will the market price change if the shipment is delayed?

The engine gives an estimate for each question, through nine analytical services.

### 7.2 Overall engine architecture

```mermaid
flowchart TD
    A[Broker Input: crop, quantity, source region]
    A --> B[Estimated need of the region]
    B --> C[Z-score supply anomaly detection]
    C --> D[Urgency scoring]
    D --> E[Price trajectory projection]
    E --> F[Seasonal context analysis]
    F --> G[Evaluate each possible destination]
    G --> H[Demand gap and price advantage]
    G --> I[Transport cost and distance]
    G --> J[Broker reliability and storage]
    G --> K[Weather risk and market saturation]
    H --> L[Ranking by money left after costs]
    I --> L
    J --> L
    K --> L
    L --> M[Ranked destinations, ROI and timing]
    M --> N[Broker can initiate shipment]
```

### 7.3 Service 1 – Estimated Need of a Region

**Algorithm:** Gradient Boosting Regressor.

The goal is to estimate how much of a crop the households of a region use in a day. This is **not a forecast of market demand**. In the app it is called "estimated need".

Input features:

1. Crop.
2. Region type.
3. Population density.
4. Market size.
5. Population.
6. Use per person and month.

Target variable: the expected need in kg per region and day. It is estimated as population × use per person. ALIP is assumed to handle 10% of it. Both are assumptions, not measurements.

Documented configuration:

| Parameter | Value |
|---|---:|
| Estimators | 100 |
| Maximum depth | 4 |
| Learning rate | 0.1 |
| Validation | Five-fold cross-validation |
| Dataset size | 510 rows: 51 regions and 10 crops |

**Why Gradient Boosting?** It builds an ensemble of decision trees sequentially. Each new tree attempts to correct errors made by the existing ensemble. This can capture nonlinear relationships involving crops and regions.

**Honest limit:** the training values come from a formula, so the model can only learn that formula again. The formula alone would give the same information. A model makes sense here only with real data, such as the daily arrivals at markets.

The estimated need is then compared with the supply on ALIP.

### 7.4 Service 2 – Z-Score Anomaly Detection

**Algorithm:** Statistical Z-score.

Purpose: Identify unusual changes in the quantity of crop supply.

ALIP maintains historical supply information over a rolling 30-day period.

\[
z=\frac{x-\mu}{\sigma}
\]

Where:

- \(x\) = current supply.
- \(\mu\) = historical average supply.
- \(\sigma\) = historical standard deviation.

The documented implementation requires at least seven historical records.

Documented interpretation:

| Absolute Z-score | Classification |
|---|---|
| Below 1.5 | Normal |
| 1.5–2.5 | Elevated |
| 2.5–3.5 | Significant |
| Above 3.5 | Critical |

For example, if historical tomato supply in a region is relatively stable but today's supply is unusually high, the system can identify an oversupply anomaly. This provides a signal for further market analysis.

### 7.5 Service 3 – Urgency Scoring Engine

This component estimates how quickly the broker should act. A market opportunity might be profitable today but unprofitable after several days.

Urgency is not just a function of supply. It also depends on perishability and market movement.

The documented scoring method combines:

- Base demand-gap score.
- Z-score anomaly boost.
- Supply trend boost.
- Time-based boost.
- Crop perishability multiplier.

General formula:

\[
U=(B+Z_b+T_b+Time_b)\times M
\]

Where:

- \(B\) = base urgency score.
- \(Z_b\) = anomaly boost.
- \(T_b\) = trend boost.
- \(Time_b\) = time-based boost.
- \(M\) = perishability multiplier.

Documented components:

- `base = min(9, ratio × 3)`
- `z_boost = min(2, z × 0.5)`
- Trend boost comes from a lookup.
- Time boost adds at least one point for a delay of three or more days.

Documented crop tiers:

| Tier | Example | Multiplier |
|---|---|---:|
| Tier 1 | Tomato | 2.0× |
| Tier 2 | Maize | 1.3× |
| Tier 3 | Rice | 1.0× |

The final urgency score is between 1 and 10.

Documented urgency categories and suggested action windows:

| Category | Suggested action window |
|---|---:|
| WATCH | Within 14 days |
| HIGH | Within 5 days |
| CRITICAL | Within 2 days |
| EMERGENCY | Within 1 day |

The purpose is to prevent brokers from making delayed redistribution decisions for highly perishable crops.

### 7.6 Service 4 – Price Trajectory Projection

This component estimates how crop prices might change when supply remains unsold.

**Method:** Analytical polynomial decay model.

The model accounts for:

- Base crop price.
- Crop-specific price elasticity.
- Time.
- Oversupply-related acceleration.

The saved methodology documents the general relationship as:

\[
P_d=P_{base}\left(1-E\cdot t^{1+0.15r}\cdot A\right)
\]

Where:

- \(P_d\) = projected price.
- \(P_{base}\) = base price.
- \(E\) = crop-specific elasticity.
- \(t\) = time.
- \(r\) = relevant risk or tier factor.
- \(A\) = acceleration factor.

A price floor is set at 30% of the base price.

Documented elasticity values:

| Crop | Elasticity |
|---|---:|
| Tomato | 0.60 |
| Rice | 0.35 |
| Wheat | 0.30 |
| Cotton | 0.25 |

A break-even calculation compares the expected loss from holding the crop with the cost of transporting it.

This is useful because the broker can evaluate whether selling now or transporting the crop is economically preferable.

**Qualification:** This is a rule-based analytical projection, not necessarily a statistical forecast trained on extensive historical prices.

### 7.7 Service 5 – Transportation Cost Calculator

Purpose: Estimate the transportation expense for moving agricultural products between regions.

The calculation uses:

- Distance between source and destination.
- Truck capacity category.
- Rate per kilometre.

Documented rates:

| Vehicle category | Rate |
|---|---:|
| Small truck | ₹25/km |
| Medium truck | ₹35/km |
| Large truck | ₹50/km |

The distance is calculated using the Haversine formula, which gives a straight line. ALIP multiplies it by 1.3 for the road. This factor is an assumption.

Basic calculation:

\[
\text{Transport Cost}=\text{Distance}\times\text{Rate}
\]

The destination's potential selling price must then be evaluated against this expense and other relevant costs.

### 7.8 Service 6 – Weather Risk Assessment

Purpose: Evaluate how weather conditions could affect transportation and crop quality.

The module integrates OpenWeatherMap forecast data and evaluates three route locations:

1. Source region.
2. Route midpoint.
3. Destination region.

Weather-related risk factors include:

- Rain.
- Wind.
- Temperature.

The weather service produces a score from 0–100. Risk categories are:

- LOW.
- MEDIUM.
- HIGH.
- CRITICAL.

Perishable crops receive stricter weather-risk treatment. For example, Tier 1 crops have a 0.5 multiplier in the documented scoring adjustment.

This makes weather risk relevant to logistics rather than treating weather as only a farming concern.

### 7.9 Service 7 – Broker Reliability Assessment

Purpose: Determine how reliable a potential receiving or trading broker is.

The system uses Bayesian-adjusted scoring.

A simple historical success rate can be misleading. For example:

- Broker A: 2 successful deals out of 2.
- Broker B: 48 successful deals out of 50.

A basic percentage would rate Broker A at 100% and Broker B at 96%, but Broker A has very little historical evidence. Bayesian adjustment addresses this small-sample problem.

\[
\text{Reliability}=\frac{successes+\alpha}{total+\alpha+\beta}
\]

Documented values:

\[
\alpha=2,\quad\beta=2
\]

The reliability score considers:

| Component | Weight |
|---|---:|
| Deal completion rate | 50% |
| Response time | 25% |
| Deal adherence | 25% |

New brokers receive a neutral starting score of 65, which is gradually adjusted as transaction history accumulates.

This is important because the reliability system should not automatically treat a new broker as unreliable simply because they have no history.

### 7.10 Service 8 – Seasonal Context Analysis

Purpose: Understand whether the current market situation is consistent with typical crop-season patterns.

This service uses agricultural domain knowledge based on ICAR/APMC seasonal information.

The documented knowledge base includes:

- Nine crops.
- Peak months.
- Agricultural seasons.
- Historical self-correction patterns.

For example, the system can consider whether the current month normally corresponds to a crop's peak availability. It uses this information to assess whether a supply imbalance is likely to correct naturally or remain significant.

### 7.11 Service 9 – Market Ranking

This is the main orchestrator of Module 7.

**Rule:** the place with the most money left after all costs comes first. If no place leaves more than selling at home, ALIP suggests selling at home.

\[
\text{Money left}=\text{weight that arrives}\times\text{price}\times(1-\text{commission and fees})-\text{truck}-\text{loading}
\]

| Cost | Value in the app | Where it comes from |
|---|---|---|
| Commission and market fee | 7% | Usual values of 5–8% in published sources. The broker can change it |
| Loading and unloading, only if sent | ₹30 per 100 kg | Assumption. The broker can change it |
| Truck | Rates of Section 7.7, one way | Project values |
| Weight lost at the market | Tomato 3.25%, onion 1.96%, used for crops that spoil at a similar speed; 0.5% for grain, cotton and soybean | Published values for tomato and onion, the rest is an assumption |
| Weight lost for each day on the road | 2%, 1% or 0.2%, by how fast the crop spoils | Assumption |

**Why not seven weights?** The first version followed Multi-Criteria Decision Analysis (MCDA) with seven hand-chosen weights: demand gap 20%, broker reliability 20%, price 15%, transport 15%, storage 10%, weather 10% and saturation 10%. In a test on past onion prices, the simple rule earned more in every period. In 2023–2024 the difference was ₹39.8 per 100 kg (95% range 29.7 to 50.2), and ₹6.3 with large markets only. The old ranking is kept in `backend/ml/seven_factors.py`, so that the test can be repeated.

ALIP still shows the estimated need, broker reliability, storage and weather of each place. They do not change the order. If a load is large compared with the estimated need, the page warns that the price could fall, because the formula does not count this.

Two kinds of places are left out:

- Places more than 500 km away.
- Critical weather for a crop that spoils quickly (tier 1).

**Limits:** the test used onion prices of single markets. The app mostly uses one approximate price per state, so its suggestion can be wrong even if the rule is right. The rule was not tested for other crops.

### Final output of the ranking engine

The broker receives:

- Ranked destination markets, with selling at home as one of the choices.
- An account for each place: sale, lost weight, commission, truck, loading and money left.
- Estimated return on investment.
- Recommended timing.
- Urgency information.
- Supporting facts and warnings.

### 7.12 Complete data flow of the Demand Analysis Engine

1. Broker provides crop, quantity, and source region.
2. Gradient Boosting estimates the need of the destination.
3. Z-score analysis identifies unusual supply conditions.
4. Urgency scoring determines how quickly the broker needs to act.
5. Price trajectory estimates the financial impact of waiting.
6. Seasonal context analyzes normal crop availability patterns.
7. For each possible destination, and for selling at home, ALIP subtracts all costs from the sale.
8. The engine ranks the destinations by the money left.
9. Need, reliability, storage and weather are added as information.
10. The broker receives recommendations and can initiate shipment tracking.

The shipment lifecycle is also documented: brokers can initiate shipments, update shipment status, and maintain a record of redistribution activity.

---

# 8. Complete Project Methodology

ALIP is not based on one single algorithm. It combines machine learning, deep learning, statistical analysis, rule-based systems, and decision-making techniques.

The overall methodology can be explained in seven stages.

## Stage 1: Problem identification and requirement analysis

First, identify the problems faced by farmers and brokers.

**Farmer requirements:**

- Crop selection.
- Plant disease detection.
- Weather advisory.
- Crop listing.

**Broker requirements:**

- Supply monitoring.
- Demand analysis.
- Destination selection.
- Transportation and reliability assessment.

The system is designed around these separate requirements.

## Stage 2: Data acquisition

Different modules use different data sources.

| Data | Source |
|---|---|
| Crop recommendation data | Kaggle Crop Recommendation dataset |
| Disease images | PlantVillage-based dataset |
| Weather information | OpenWeatherMap |
| Soil information | Regional soil database |
| Geographic information | Regional coordinate database |
| Historical supply | MongoDB |
| Broker transaction information | MongoDB |
| Seasonal information | Agricultural reference data, including ICAR/APMC knowledge |

## Stage 3: Data preprocessing

Each model requires different preprocessing.

### Crop recommendation

- Prepare numerical soil and weather features.
- Encode crop labels.
- Split the dataset into training and testing sets.
- Prepare the feature vector for Random Forest.

### Disease detection

- Resize images.
- Convert images into tensors.
- Normalize pixel values.
- Organize image labels by disease class.
- Prepare the dataset for transfer learning.

### Market analysis

- Organize historical supply records.
- Calculate regional supply statistics.
- Prepare crop and location features.
- Calculate the costs of each trip for the ranking engine.

## Stage 4: Model development

Different algorithms are developed for their respective tasks.

| Module | Algorithm |
|---|---|
| Crop Recommendation | Random Forest |
| Disease Detection | EfficientNet-B0 |
| Demand Threshold | Gradient Boosting |
| Anomaly Detection | Z-score |
| Urgency | Composite scoring |
| Price Trajectory | Polynomial decay |
| Broker Reliability | Bayesian adjustment |
| Market Ranking | Money left after all costs |

Weather advisory is handled primarily using predefined decision rules.

## Stage 5: Model and system evaluation

Models are evaluated using appropriate techniques.

### Classification

- Accuracy.
- Precision.
- Recall.
- F1-score.
- Confusion matrix.

### Regression

- R².
- Cross-validation.
- Prediction error analysis.

### Decision-support engine

- Reasonableness of destination rankings.
- Consistency of calculated scores.
- Transportation-cost comparisons.
- Reliability of threshold and risk calculations.

A high classification accuracy does not automatically establish that the full agricultural platform makes good decisions. The decision-support modules need their own evaluation.

## Stage 6: Backend integration and deployment

Once the models and analytical services are available:

1. Trained models are stored.
2. The FastAPI backend loads the models and services.
3. Frontend requests are routed to appropriate endpoints.
4. The backend retrieves the required data.
5. Models perform predictions or analytical services perform calculations.
6. The output is returned to the frontend.

## Stage 7: User-facing decision support

The final output is delivered through the dashboards.

Rather than requiring farmers and brokers to understand individual ML algorithms, ALIP presents understandable information:

- Recommended crops.
- Detected diseases.
- Treatment information.
- Agricultural operation alerts.
- Available crop listings.
- Supply imbalances.
- Ranked distribution opportunities.

This final stage converts individual AI components into a usable agricultural decision-support platform.

---

# 9. Technology Stack

The following technology stack is recorded in the detailed methodology document.

| Component | Technology | Responsibility |
|---|---|---|
| Frontend | React 19 | Web interface |
| Routing | React Router 7 | Navigation and role-specific routes |
| Styling | CSS | Interface design |
| Charts | Recharts 3.8 | Data visualization |
| Animations | Framer Motion | UI animations |
| Icons | Lucide React | Interface icons |
| Backend | FastAPI | APIs and business logic |
| Programming language | Python | Backend and AI |
| Database | MongoDB Atlas | Persistent data storage |
| Database driver | Motor | Asynchronous database access |
| ML | scikit-learn | Classification and regression |
| Deep Learning | PyTorch | Disease detection |
| Image processing | Torchvision, Pillow | Image preprocessing |
| Numerical processing | NumPy, Pandas | Dataset processing |
| Model serialization | Joblib | Saving trained ML models |
| Weather | OpenWeatherMap | Current and forecast data |
| Generative AI | Google Gemini | Contextual agricultural advice |
| Authentication | JWT + bcrypt | User security |

---

# 10. Database Design

The system uses six MongoDB collections.

| Collection | Module | Purpose |
|---|---|---|
| `users` | Authentication | Farmer and broker accounts with hashed passwords |
| `market_data` | Market Operations | Crop listings |
| `market_alerts` | Notifications | Notifications for users, with their read state |
| `supply_history` | Demand Analysis | Daily supply snapshots for Z-score analysis |
| `shipment_log` | Demand Analysis | Shipments, with their ratings (1–5 stars) |
| `disease_scans` | Disease Detection | Saved disease scans |

The documentation notes a compound index on `supply_history` using region, crop, and date.

## 10.1 Why MongoDB?

The application manages different types of data, including user profiles, crop listings, shipment information, historical supply records, and ratings. MongoDB's document-oriented structure makes it convenient to maintain these different records.

Motor provides asynchronous database access for the FastAPI backend.

## 10.2 Conceptual data relationships

- One user account has a farmer or broker role.
- A farmer can create multiple crop listings.
- A crop listing belongs to a particular region and crop.
- Regional supply history records how supply changes over time.
- A broker can manage multiple shipments.
- Completed deals can contribute to broker reliability ratings.
- Market alerts are associated with relevant events.

These are conceptual relationships. MongoDB does not require the same relational-table structure as a traditional relational database.

---

# 11. Algorithms Used Across ALIP

This table is useful for technical interviews and project viva examinations.

| No. | Algorithm / Technique | Category | Application |
|---:|---|---|---|
| 1 | Random Forest | Supervised ML | Crop classification |
| 2 | EfficientNet-B0 | CNN / Deep Learning | Plant disease identification |
| 3 | Softmax | Neural network output | Disease probability distribution |
| 4 | Gradient Boosting Regressor | Supervised ML | Estimated need of a region |
| 5 | Z-score | Statistics | Supply anomaly detection |
| 6 | Linear Regression | Statistics | Trend slope estimation |
| 7 | Polynomial Decay | Analytical modelling | Crop price projection |
| 8 | Price Elasticity | Economic modelling | Supply-price impact |
| 9 | Bayesian Adjustment | Probabilistic statistics | Broker reliability |
| 10 | Money left after all costs | Cost formula | Market destination ranking |
| 11 | Haversine Formula | Geospatial mathematics | Regional distance calculation |
| 12 | Rule-Based Engine | Heuristics | Weather-based decisions |

**Important:** Not every algorithm in this table is an ML model. Z-score, Haversine, polynomial decay, and weighted scoring are mathematical or analytical techniques. This distinction matters when explaining the project's AI contribution.

---

# 12. Scope and Significance

## 12.1 What ALIP covers

- Web-based agricultural decision support.
- Farmer and broker dashboards.
- Crop recommendation.
- Image-based disease classification.
- Weather-based operation recommendations.
- Agricultural marketplace.
- Regional supply aggregation.
- Comparison of destination markets for brokers.
- Shipment and reliability tracking.
- AI-assisted agricultural explanations.

## 12.2 What is outside the documented scope

The original project scope explicitly excludes large-scale deployment with advanced IoT systems and real-time government data integration.

The system therefore should not be described as an IoT-powered automatic farming system or a live government-market-data integration platform unless those capabilities have subsequently been implemented and verified.

## 12.3 Intended benefits

These are aims. None of them was measured with users. In a [trial with 933 farmers in Maharashtra](https://www.povertyactionlab.org/print/pdf/node/2457), phone messages with prices, weather and crop advice had no average effect on the prices farmers received or on their losses. So an app alone may not be enough.

### For farmers

- Better-informed crop choices.
- Earlier disease identification.
- Easier access to weather-based agricultural guidance.
- Digital crop listing.

### For brokers

- Better regional supply visibility.
- More structured demand analysis.
- Transportation-cost estimation.
- Alternative market identification.
- Better-informed distribution decisions.

### For the agricultural ecosystem

The aim is to help crops reach places that need them. No effect on waste, prices or incomes was measured.

---

# 13. Technical Limitations and Improvement Areas

The project has a broad integration scope, particularly because of the broker intelligence engine. However, not every analytical result should be presented as scientifically proven or production-ready without appropriate evaluation.

## 13.1 Crop recommendation dataset

The model uses 2,200 samples and 22 crop classes from the Kaggle dataset. However, the soil information supplied during real-world inference comes from a regional lookup database. This means the recommendation may not represent the actual soil composition of an individual farm.

**Improvement:** Integrate real soil-test results or verified soil data from the specific farm.

## 13.2 Disease detection generalization

PlantVillage-based datasets contain many controlled images. Actual field images may have:

- Different lighting.
- Complex backgrounds.
- Multiple leaves.
- Partially visible diseases.
- Different image quality.

A model performing well on the dataset may not perform equally well in real agricultural environments. The current model shows this clearly: 98.6% of the app's answers were right on laboratory photos, but only 68.4% on field photos (78 of 114 answers, with the right crop already chosen). Another 14 field photos got no answer, so 60.9% of all 128 photos were answered correctly.

The model also never saw pictures without leaves. It can give a chart or a logo a disease name.

**Improvement:** Collect field photos from India with labels from an expert, and train with pictures that show no leaf.

## 13.3 Demand threshold dataset

The Gradient Boosting model is trained on 510 estimated values, not on real demand. A good score only shows that it copies the estimate.

**Improvement:** Collect historical supply and demand information across more crops, regions, and seasons.

## 13.4 Price prediction

The price trajectory uses an analytical polynomial decay formula. It is not documented as a model trained against a large historical market-price dataset.

**Improvement:** Treat the current method as a rule-based economic projection and validate it against historical prices. For a stronger forecasting component, collect market-price time series and evaluate a suitable forecasting model.

## 13.5 Transportation distance

Haversine calculates geographical straight-line distance. Actual vehicle travel distances are different because roads, traffic, and road conditions affect the route.

**Improvement:** Integrate a road-routing service to estimate practical travel distances.

## 13.6 Weather advisory

The operation thresholds are predefined. They might not be equally suitable for every crop, geographical region, soil condition, or agricultural practice.

**Improvement:** Validate and localize the rules using appropriate agricultural guidance and domain expertise.

## 13.7 Market integration

The market intelligence operates on information available within the platform and its documented reference datasets. It should not be presented as though it continuously obtains complete live supply and demand information from all Indian agricultural markets.

**Improvement:** Integrate verified market data sources and clearly show data freshness and provenance.

## 13.8 Notifications

The system uses frontend polling. That is different from WebSocket-based instantaneous event delivery.

**Improvement:** A push-based or WebSocket architecture could be considered if true instantaneous updates are required.

---

# 14. Differences From the Original Design

The original design differs from the finished system in these points. This document describes the finished system.

| Topic | Original design | Finished system |
|---|---|---|
| Disease model | MobileNetV2, 10 classes | EfficientNet-B0, 20 classes, newly trained in December 2026 |
| Demand data | 56 samples | 510 rows (51 regions, 10 crops), estimated from population and use per person |
| Demand model inputs | Crop, season, region type, population density, market size, month | Season and month left out, because no source gives demand by month. Population and use per person added |
| Regions | 45 | 51 |
| Seasonal patterns | Ten crops | Nine crops have a pattern. Banana has none |
| Collections | Eight | Six. `farmer_data`, `broker_data` and `deal_ratings` are not needed, and `disease_scans` was added |
| JSON storage | Used if MongoDB is unavailable | Only if `STORAGE_MODE=local` is set, so data never splits without notice |
| Basic supply check | Fixed thresholds | Kept as a basic check. Alerts compare a region with its own last 30 days |
| Route weather | Source, midpoint, destination | The same, for the ten best places only, to stay within the free limit |
| Extra crop model | Not mentioned | LightGBM model of past crops by district, for 8 states, labelled as an extra |

Earlier reports also mention Flask and a 15-class disease model with about 88% accuracy (87% precision, 91% recall, 89% F1-score). Those belong to an earlier experiment and must not be used for this system.

---

# 15. Project Explanation for Presentation or Viva

## 15.1 Project explanation

**ALIP** is a web app that supports farmers and brokers with decisions about crops. The methods are known. Our work was to join them in one working system, to test them, and to report their limits.

Large services such as Bharat-VISTAAR and Plantix are much stronger for farmer advice. We looked more closely at another step: helping a broker compare places to send a crop.

The farmer side has three tools. A Random Forest suggests crops from soil and weather values. An EfficientNet-B0 model looks at a leaf photo. When the farmer had chosen the right crop, 78 of its 114 answers on field photos were right (68.4%), so the app calls each result a possibility and advises farmers to ask an expert. Fixed rules turn the weather forecast into advice for spraying, watering and harvesting.

Farmers can list their harvest, and brokers can make offers. For a crop that a broker has bought, ALIP compares the places within 500 km with selling at home, and shows the money left after commission, lost weight, truck and loading.

Our first ranking used seven weights that we chose by hand. We tested it on eleven years of onion prices, and a simpler rule earned more: the most money left after all costs. So we replaced our own ranking. The difference is small in large markets. The app's prices are still one fixed set per state from 29 December 2026, and some costs are assumptions.

The system uses React, FastAPI, MongoDB and Python machine learning libraries. The whole journey, from registration to a rated shipment, works with a real database, live weather and Gemini, and automated tests cover it.

## 15.2 Short explanation

ALIP is a web app with separate screens for farmers and brokers. Farmers get crop suggestions, a check of leaf photos and weather advice, and can list their harvest. Brokers can make offers, compare places to send a crop, and follow shipments. The methods are known. Our contribution is a tested system that joins them and states its limits openly. The market comparison uses the rule that won our test on past onion prices, but its prices are fixed state prices, not live ones.

## 15.3 What to say, and what not to claim

| Do not claim | Say this instead |
|---|---|
| "ALIP is the first" or "a novel AI" | "The methods are known. We joined them, tested them and report the limits." |
| "99% accurate for farmers" | "99.3% on held-out rows of a clean public dataset. Not tested on farms." |
| "68.4% accurate in the field" (alone) | "68.4% of the answers, with the right crop chosen. The model alone gets 56.3%." |
| "It predicts demand" | "It estimates household use from population and use per person." |
| "It shows live market prices" | "It uses fixed state prices from 29 December 2026, or ALIP's own listings if there are enough." |
| "It finds the most profitable market" | "It ranks places by the money left after all costs. On past onion prices this rule beat our first ranking. The prices in the app are approximate." |
| "It increases income" or "reduces waste" | "It is meant to support decisions. We have not measured income or waste." |

## 15.4 Hard questions

- **Bharat-VISTAAR and Plantix exist. Why build this?** They are much stronger for farmer advice. We studied how a broker compares markets, and tested our own advice on real past prices.
- **Why did you remove your seven weights?** We tested them on eleven years of onion prices, and a simpler rule earned more in every period. We found and corrected a fault in our cleaning code after opening the final years; the answer did not change.
- **Did you test it for other crops?** No. Only onions had usable prices. For other crops the rule is the same, but unproven, and some loss values are assumptions.
- **Your demand model learned your own formula. Why use machine learning?** That is right. It adds no knowledge about real demand. The formula alone would be clearer.
- **You missed your own 70% target. Why show the leaf check?** We report the miss. The app gives a possibility, names no chemical product and sends the farmer to an expert.
- **What happens with a picture of a logo?** It can wrongly get a disease name, because the model never saw pictures without leaves.
- **What if everybody follows the same advice?** The best market fills up and its price falls. ALIP warns if a load is large for the estimated need, but it cannot say how far the price falls.
- **Who has used it?** No farmer, broker or expert yet.

---

# 16. What Makes ALIP Different?

**Not the algorithms, and not the idea of one platform.** Both exist elsewhere (see Section 2.1).

What can be said fairly:

1. **The broker's workflow.** Farmer listings, offers, a comparison of markets by several factors, and shipments with ratings are joined. This mix is less common.
2. **It works from end to end.** Both roles can follow the whole journey, and automated tests cover it.
3. **It states its limits.** Laboratory and field results stand side by side. The app says "may be", shows where a price comes from, and labels estimates as estimates.

4. **It tested its own advice.** A [test on eleven years of onion prices](PRICE_TEST_RESULTS.md) showed that a simpler rule earned more than our first ranking, so we replaced it.

---

# 17. Project Revision Checklist

Use this checklist to assess whether you can explain the project without relying on notes.

## 17.1 Project fundamentals

- [ ] Explain what already exists, and which question ALIP leaves open (Section 2.1).
- [ ] Explain the farmer and broker roles.
- [ ] Explain why the broker side was chosen as the main topic.

## 17.2 Architecture

- [ ] Explain the four architectural layers.
- [ ] Explain React, FastAPI, and MongoDB responsibilities.
- [ ] Explain how API requests reach individual services.
- [ ] Explain external API integration.

## 17.3 AI and machine learning

- [ ] Explain Random Forest and its seven input features.
- [ ] Explain EfficientNet-B0 and transfer learning.
- [ ] Explain softmax and image preprocessing.
- [ ] Explain Gradient Boosting, and why it only learned the formula for the estimated need.

## 17.4 Analytical intelligence

- [ ] Explain Z-score anomaly detection.
- [ ] Explain urgency scoring and perishability.
- [ ] Explain price trajectory and elasticity.
- [ ] Explain Bayesian broker reliability.
- [ ] Explain Haversine distance.
- [ ] Explain the money left after all costs, and why it replaced the seven weights (MCDA).

## 17.5 System design

- [ ] Explain all seven modules.
- [ ] Explain the database collections.
- [ ] Explain the complete listing-to-shipment workflow.
- [ ] Explain project limitations and evaluation.

---

## Final Assessment

The project is a well tested system built on a common idea. The biggest challenge in presenting ALIP is not memorizing every library. It is being able to justify why each algorithm was chosen, how information moves through the architecture, how the modules work together, and what limitations remain.

A strong technical explanation should distinguish:

1. **ML/DL predictions** – such as Random Forest crop classification and EfficientNet-B0 disease classification.
2. **Statistical and analytical calculations** – such as Z-score, Bayesian adjustment, price decay, and Haversine distance.
3. **Rule-based decision support** – such as the weather-operation rules.
4. **Decision orchestration** – such as the ranking by money left after all costs.

The strongest points to show are the working journey from farmer to broker, the tests, and the open reporting of weak results.

---

# 18. Final Results

Every number here comes from a saved file in `backend/evaluation/` or `backend/data/`, and can be repeated with the scripts in `backend/scripts/`. The figures are in `backend/journal_figures/`.

## 18.1 Crop recommendation

The Random Forest scores 99.3% accuracy on 440 rows that were kept out of training. In five-fold cross-validation:

| Model | Accuracy |
|---|---:|
| Random Forest (used) | 99.5% |
| K nearest neighbours | 98.1% |
| Support vector machine | 97.8% |
| Logistic regression | 97.4% |

With a random error of 10% of each input's standard deviation, accuracy falls to 95.5%, and with 25% to 79.3%.

**This is not accuracy on real farms.** The public dataset is very regular. In the app, soil and rainfall values by location are estimates, so results by location are weak.

## 18.2 Plant disease detection

| | Laboratory photos (PlantVillage) | Field photos (PlantDoc) |
|---|---|---|
| Test photos of our crops | 2,995 | 128 |
| Model alone, all 20 classes: accuracy | 98.4% | 56.3% |
| Model alone: macro F1 | 0.984 | 0.557 |
| App, right crop chosen: got an answer | 99.9% | 89.1% |
| App, right crop chosen: right when answered | 98.6% | **68.4%** (78 of 114) |
| App, right crop chosen: right, of all photos | about 98.5% | 60.9% (78 of 128) |
| Leaves of other plants refused | 99.5% | 98.8% |

On the 15 project photos, 10 answers were right, 3 were wrong and 2 photos got no answer.

Always report the laboratory and field results together. Weak points:

- The field test is small, so its result can be off by about 9 points in either direction.
- It has no photos of healthy corn, healthy potato, target spot and spider mites.
- The most common mistakes are between diseases that look alike, such as early and late blight on potato.
- For an earlier model, 97.34% was reported on PlantVillage, but only 7 of the 15 project photos (46.7%) were right. Its file is missing, so it cannot be tested again.

## 18.3 Demand model

Tested on regions left out of training. The target is an estimate from population and use per person, not measured demand.

| Method | R² | Median difference from the estimate |
|---|---:|---:|
| Gradient Boosting (used) | 0.887 | 4.6% |
| Only the inputs of the original design | 0.405 | 51.0% |
| Same value for every region | 0.004 | 84.9% |

The target comes from a formula, so this only shows how well the model learned that formula. It says nothing about real demand.

## 18.4 Market ranking

**The ranking in the app** was chosen by a [test on past onion prices](PRICE_TEST_RESULTS.md). An automated test checks that the app suggests the same place as the rule that won.

**The former ranking with seven factors:** 20 cases (five regions, four crops) were ranked again without each factor, on an empty platform:

| Factor left out | Best market changes |
|---|---:|
| Price advantage | 10 of 20 |
| Demand gap | 5 of 20 |
| Transportation | 3 of 20 |
| Reliability, storage, weather, saturation | 0 of 20 |

The last four have the same value everywhere until brokers, listings and live weather exist, so this test cannot judge them. It shows how that ranking reacted, not whether it was right.

## 18.5 Response times

50 requests one after the other, server and client on the same computer, local files instead of MongoDB, sample data, no internet services.

| Request | Median | Slowest |
|---|---:|---:|
| Start page | 1 ms | 2 ms |
| Login | 354 ms | 390 ms |
| Crop recommendation | 12 ms | 16 ms |
| Listing search | 4 ms | 5 ms |
| Regional supply | 3 ms | 4 ms |
| Notifications | 4 ms | 6 ms |
| Shipments | 3 ms | 4 ms |
| Demand analysis | 8 ms | 12 ms |

Login is slow on purpose: bcrypt makes guessing passwords expensive. Weather, Gemini and disease detection were not measured. An online system will be slower.

## 18.6 What was tested

- The full journey of Section 5.3, from crop choice to a delivered and rated shipment, as an automated test. The same journey was followed in a browser with sample data and sample weather, up to the accepted shipment.
- Access for every address of the backend: login needed, right role needed, and only the owner's own data.
- The same journey with a real MongoDB Atlas database, live weather and Gemini on 31 December 2026, from registration to the rated shipment. A leaf check took 1.5 seconds and a market comparison 0.7 seconds.
- **Not tested:** a live website, use by real farmers or brokers, the advice by an agriculture expert, and the market ranking against the real earnings of brokers. Its rule was only [tested on past onion prices](PRICE_TEST_RESULTS.md).
