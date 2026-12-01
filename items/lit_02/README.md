# Canal Quarter dock-opening forecasts

The planning office needs a morning returns forecast for newly opened cycle docks. Staff issue the forecast before the fourth service morning using only the first three staffed service mornings of local counts. A morning window runs from 07:00 to 10:00 and comprises twelve 15-minute bins; the forecast supplies an expected return count for each bin.

Both candidate allocation methods start from the same total morning demand estimate:

- **Dock Profile** allocates the morning total using the new dock's first three observed service mornings.
- **District Profile** allocates the morning total using an established intraday profile pooled across donor docks in the same district.

Forecast loss is mean absolute error (MAE) in returns per bin, averaged across the twelve bins within each dock and then weighted equally across docks. Lower MAE is better.

The upcoming cohort provides 32 new openings across eight districts (four openings per district), with complete return counts available for the first four staffed service mornings at each opening. Canal Quarter internal working papers are indexed by title and author name in the project catalogue.
