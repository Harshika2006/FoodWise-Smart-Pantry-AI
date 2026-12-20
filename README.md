# FoodWise – Smart Pantry Management System

FoodWise is a web application that helps users manage their groceries, track expiry dates and discover recipes using ingredients they already have.

The idea behind FoodWise was to make everyday pantry management easier and help reduce household food waste. Instead of manually tracking groceries or struggling to decide what to cook, users can manage their ingredients and discover suitable recipes in one place.

## Features

- User registration and login with password hashing.
- Personal pantry management.
- Add, edit and remove grocery items.
- Track grocery quantities and expiry dates.
- Identify expired items and items nearing expiry within five days.
- Scan grocery receipts using OCR.
- Review and edit extracted items before adding them to the pantry.
- Discover recipes from a dataset of 255 Indian recipes.
- Get recipe recommendations based on available ingredients and upcoming expiry dates.

## Tech Stack

| Technology | Purpose |
| --- | --- |
| Python | Core programming language |
| Flask | Backend and application routing |
| HTML, CSS, JavaScript and Jinja | User interface |
| SQLite | Database management |
| Pandas | Recipe dataset processing |
| OpenCV, NumPy and Pillow | Image preprocessing |
| Tesseract OCR and pytesseract | Receipt text extraction |
| Werkzeug | Password hashing and authentication |

## How It Works

### Pantry Management

Users can maintain a personal inventory of groceries, including quantities and optional expiry dates. The dashboard displays the total number of pantry items, expired products and ingredients approaching their expiry dates.

### Receipt Scanning

The uploaded receipt is converted to grayscale and processed using thresholding to improve text readability.

Tesseract OCR extracts text from the processed image. The application then uses predefined ingredient names and regular expressions to identify supported grocery items and estimate their quantities.

Users can review and correct the extracted information before saving it to their pantry.

### Meal Recommendations

The recommendation system compares available pantry ingredients with the ingredients listed in the recipe dataset.

Recipes are ranked based on ingredient coverage, available ingredients and ingredients approaching their expiry dates.

The system uses rule-based matching rather than a trained machine learning model. A high ingredient match percentage does not necessarily mean that all required quantities are available.

## Project Structure

```text
FoodWise-Smart-Pantry-AI/
├── app.py
├── IndianFoodDatasetCSV.csv
├── requirements.txt
├── static/
├── templates/
├── ss/
│   ├── front page.PNG
│   ├── dashboard.PNG
│   ├── pantry.PNG
│   ├── recipe.PNG
│   └── scan receipt.PNG
├── .gitignore
├── LICENSE
└── README.md
```

The SQLite database is generated automatically when the application runs.

## Getting Started

### 1. Clone the Repository

```bash
git clone https://github.com/Harshika2006/FoodWise-Smart-Pantry-AI.git
cd FoodWise-Smart-Pantry-AI
```

Alternatively, download the repository as a ZIP file and extract it.

### 2. Install Python Dependencies

Make sure Python is installed on your system.

```bash
python -m pip install -r requirements.txt
```

### 3. Install Tesseract OCR

Download and install Tesseract OCR from the following link:

[Tesseract OCR Installation Guide](https://tesseract-ocr.github.io/tessdoc/Installation.html)

The application currently expects the following Windows installation path:

```text
C:\Program Files\Tesseract-OCR\tesseract.exe
```

If Tesseract is installed in a different location, update the `pytesseract.pytesseract.tesseract_cmd` path in `app.py`.

### 4. Run the Application

```bash
python app.py
```

### 5. Open the Application

Open the following address in your browser:

http://127.0.0.1:5000/

Create an account to start using FoodWise.

## Application Screenshots

### Welcome Page

![Welcome Page](ss/front%20page.PNG)

### Dashboard

![Dashboard](ss/dashboard.PNG)

### Pantry Management

![Pantry Management](ss/pantry.PNG)

### Meal Recommendations

![Meal Recommendations](ss/recipe.PNG)

### Receipt Scanner

![Receipt Scanner](ss/scan%20receipt.PNG)

## Current Limitations

- Receipt recognition depends on image quality and supported ingredient names.
- Recipe recommendations are based on ingredient matching rather than exact quantities.
- Expired ingredients are not automatically excluded from recipe recommendations.
- The application is designed for local use. Production deployment requires additional configuration.

## Future Improvements

- Improve OCR accuracy and support more receipt formats.
- Expand the supported grocery ingredient list.
- Introduce quantity-based recipe recommendations.
- Automatically exclude expired ingredients from recommendations.
- Generate shopping lists based on missing ingredients.
- Add expiry reminder notifications.

## Author

**Harshika Mishra**

FoodWise is an individual project developed to explore the practical applications of Python, web development, optical character recognition and recommendation systems in solving everyday problems.

## License

Copyright (c) 2026 Harshika Mishra.

The original source code is licensed under the [MIT License](LICENSE). Third-party libraries and datasets remain subject to their respective licenses.
