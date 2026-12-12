# FoodWise – Smart Pantry AI

FoodWise is a web application that helps users keep track of groceries, monitor expiry dates and decide what to cook using ingredients they already have.

I wanted to make everyday pantry management a little easier. Instead of keeping a manual list of groceries or figuring out what to cook from scratch, users can manage their ingredients in one place and get recipe suggestions based on their pantry.

## Features

- Create an account and maintain a personal pantry.
- Add, edit and remove groceries along with their quantities and optional expiry dates.
- View expired items and ingredients that will expire within the next five days.
- Upload a grocery receipt and extract supported food items using OCR.
- Review and edit the extracted items before adding them to the pantry.
- Discover recipes from a dataset of 255 Indian food recipes.
- View ingredient match percentages and recipe suggestions that prioritize ingredients nearing expiry.

## Tech Stack

| Technology | Purpose |
| --- | --- |
| Python and Flask | Backend and application routes |
| HTML, CSS, JavaScript and Jinja | Web interface |
| SQLite | User accounts and pantry data |
| Pandas | Recipe dataset processing |
| OpenCV, NumPy and Pillow | Receipt image preprocessing |
| Tesseract OCR and pytesseract | Text extraction from receipts |
| Werkzeug | Password hashing |

## How It Works

### Receipt scanning

The uploaded receipt is converted to grayscale and processed using thresholding to improve text readability. Tesseract extracts the text, and the application uses a predefined list of food names and regular expressions to identify ingredients and estimate quantities. Users can correct the extracted information before saving it.

### Meal recommendations

The recommendation system compares pantry ingredients with the ingredients listed in the recipe dataset. It handles some common ingredient aliases and ranks recipes using ingredient coverage, available ingredients and ingredients that are close to expiry.

The recommendations use rule-based matching rather than a trained machine learning model. A high match percentage does not necessarily mean that every ingredient or the required quantity is available.

## Project Structure

```text
SmartPantryAi/
├── app.py                   # Flask application and recommendation logic
├── IndianFoodDatasetCSV.csv # Recipe dataset
├── receipt.png              # Example receipt
├── static/
│   └── style.css
├── templates/               # HTML templates
└── foodwise.db               # Local database (generated when the app runs)
```

## Getting Started

Make sure Python and Tesseract OCR are installed on your system.

1. Download or clone this repository and open a terminal in the project folder.
2. Install the Python dependencies:

   ```bash
   python -m pip install flask pandas numpy opencv-python pytesseract pillow
   ```

3. Install [Tesseract OCR](https://tesseract-ocr.github.io/tessdoc/Installation.html). The application currently expects the following Windows installation path:

   ```text
   C:\Program Files\Tesseract-OCR\tesseract.exe
   ```

   Update `pytesseract.pytesseract.tesseract_cmd` in `app.py` if your installation is in a different location. On other operating systems, configure the executable path accordingly.

4. Start the application:

   ```bash
   python app.py
   ```

5. Open `http://127.0.0.1:5000/` in your browser. Create an account to get started.

The SQLite database and its tables are initialized automatically when running `app.py`.

## Current Limitations

- Receipt recognition works with a limited list of known food items and depends on image quality.
- Recipe suggestions are based on ingredient names and expiry dates, not exact recipe quantities.
- The application does not automatically remove expired items from recipe matching. Always check whether ingredients are safe to use.
- This is a local development application; the secret key and debug settings need to be changed before deployment.

## Future Improvements

- Expand receipt recognition to support more grocery items and receipt formats.
- Add quantity-aware recipe matching and exclude expired ingredients.
- Suggest missing ingredients and generate shopping lists.
- Add expiry reminders.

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


## Author

Harshika Mishra

