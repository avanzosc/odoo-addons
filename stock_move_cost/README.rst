.. image:: https://img.shields.io/badge/licence-AGPL--3-blue.svg
    :target: http://www.gnu.org/licenses/agpl-3.0-standalone.html
    :alt: License: AGPL-3

===============
Stock move cost
===============

This module adds cost information to stock moves and stock move lines.

**Stock move lines**

* New fields *Cost Unit Price* and *Cost* (quantity * cost unit price).
* When a move line is created or modified, its cost unit price is set as follows:

  #. If the line has a lot with a purchase price, the purchase price of the lot.
  #. Otherwise, if the line has no cost unit price yet and the product has a cost
     price: the unit price of the purchase order line linked to the move, or the
     cost price of the product if there is no purchase order line.

* A cost unit price entered manually is kept, unless the lot of the line has a
  purchase price: in that case, the price of the lot is set again the next time
  the line is modified.
* New action *Put Cost*, to set the cost unit price of the selected move lines
  using the same rules.

**Stock moves**

* New field *Cost*: sum of the costs of its move lines.
* New field *Cost Unit Price*: cost / quantity.
* New field *Estimated Cost*: demanded quantity * cost unit price.

The new fields are shown in the list and form views of both models, and the list
views display the totals of the costs.

Configuration
=============

Access to costs depends on the *Product costs* permissions of the user, defined in
the ``product_cost_security`` module:

* *Read*: the user can see the cost fields in the views. Without this permission,
  the pivot view of stock move lines and the pivot and graph views of stock moves
  are also hidden.
* *Edit*: the user can also run the *Put Cost* action.

Usage
=====

The costs of the existing stock moves and move lines are not calculated when the
module is installed. To set them:

#. Open the list of stock move lines and select the lines.
#. Click on *Actions > Put Cost*.

The costs of the related stock moves are updated from their move lines.

Bug Tracker
===========

Bugs are tracked on `GitHub Issues
<https://github.com/avanzosc/odoo-addons/issues>`_. In case of trouble,
please check there if your issue has already been reported. If you spotted
it first, help us smash it by providing detailed and welcomed feedback.

Do not contact contributors directly about support or help with technical issues.

Credits
=======

Contributors
------------

* Ana Juaristi <anajuaristi@avanzosc.es>
* Alfredo de la Fuente <alfredodelafuente@avanzosc.es>
