# Surprise Sandwich gallery data

The app's Gallery tab reads and writes this branch. It is kept apart from `main` so a new post doesn't redeploy the app.

- `entries/<id>.json`: one shared sandwich (ingredients, rating, notes, what Claude would have made)
- `photos/<id>.jpg`: its photo, if it has one

To take a post down, delete its `entries/` file and its photo.
