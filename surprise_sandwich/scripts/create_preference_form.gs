/**
 * Builds the "Favorite Sandwiches" preference form in Google Forms.
 *
 * How to run
 *   1. Go to https://script.google.com and click "New project".
 *   2. Delete the starter code, paste this whole file in, and click Save.
 *   3. Pick createPreferenceForm in the function menu and click Run.
 *      Google asks you to allow the script to manage your forms the first time.
 *   4. Open View > Logs (or Execution log). It shows the link to edit the form and the link to share.
 *
 * What the form asks
 *   - Your name
 *   - For each of 3 favorite sandwiches: its name, why you love it, the bread and up to 5 other ingredients.
 *     Each one is rated 0-10 on salty, sweet, acidic, savory, fatty, crunchy and creamy.
 *   - Likes and dislikes, dietary restrictions and how adventurous you are (same as the first form).
 *
 * Column names in the exported responses CSV look like
 *   "Sandwich #1: ingredient 2"            -> what the ingredient is
 *   "Sandwich #1: ingredient 2 ratings [Salty]"  -> its 0-10 salty rating
 */

var FORM_TITLE = 'Favorite Sandwiches: Flavor Ratings';
var NUM_SANDWICHES = 3;
var NUM_FILLINGS = 5;        // ingredients besides the bread
var REQUIRED_FILLINGS = 2;   // the first 2 fillings must be filled in
var QUALITIES = ['Salty', 'Sweet', 'Acidic', 'Savory', 'Fatty', 'Crunchy', 'Creamy'];
var SCALE = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', '10'];
var SCALE_HELP = '0 = not at all, 5 = noticeable, 10 = the strongest it could be.';

function createPreferenceForm() {
  var form = FormApp.create(FORM_TITLE)
    .setDescription(
      'Tell us about 3 sandwiches you love. For each ingredient, rate how salty, sweet, acidic, ' +
      'savory, fatty, crunchy and creamy it is on a 0-10 scale. ' + SCALE_HELP + '\n\n' +
      'COMP 440 final project (Surprise Sandwich). Takes about 10 minutes.')
    .setProgressBar(true);

  form.addTextItem().setTitle('Your first name').setRequired(true);

  for (var s = 1; s <= NUM_SANDWICHES; s++) {
    form.addPageBreakItem()
      .setTitle('Sandwich #' + s)
      .setHelpText('List the bread and each ingredient, then rate each one. ' +
                   'If your sandwich has fewer than ' + NUM_FILLINGS + ' fillings, leave the extra ones blank.');

    var p = 'Sandwich #' + s + ': ';
    form.addTextItem().setTitle(p + 'name or short description').setRequired(true);
    form.addParagraphTextItem().setTitle(p + 'why do you love it?');

    form.addTextItem().setTitle(p + 'bread').setRequired(true);
    addRatingGrid(form, p + 'bread', true);

    for (var i = 1; i <= NUM_FILLINGS; i++) {
      var required = i <= REQUIRED_FILLINGS;
      form.addTextItem()
        .setTitle(p + 'ingredient ' + i)
        .setHelpText(required ? '' : 'Optional')
        .setRequired(required);
      addRatingGrid(form, p + 'ingredient ' + i, required);
    }
  }

  form.addPageBreakItem().setTitle('About you');
  form.addParagraphTextItem()
    .setTitle('Likes and dislikes')
    .setHelpText('e.g. "I love pickled onions. I hate soggy bread or anything too spicy."');
  form.addTextItem().setTitle('Dietary restrictions or allergies');
  form.addScaleItem()
    .setTitle('How adventurous are you with sandwiches?')
    .setBounds(1, 5)
    .setLabels('I order the same thing every time', 'Surprise me with anything')
    .setRequired(true);

  Logger.log('Edit the form:  ' + form.getEditUrl());
  Logger.log('Share this link: ' + form.getPublishedUrl());
}

// One grid per ingredient: a row per quality, columns 0-10.
function addRatingGrid(form, title, required) {
  form.addGridItem()
    .setTitle(title + ' ratings')
    .setHelpText('How much of each quality does it have? ' + SCALE_HELP)
    .setRows(QUALITIES)
    .setColumns(SCALE)
    .setRequired(required);
}
