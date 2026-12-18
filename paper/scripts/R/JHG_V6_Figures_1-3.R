# =============================================================================
# Shanghai Cadastre (JHG, manuscript V6): Figures 1-3
# International Settlement, eight land-assessment surveys, 1903-1933
#
#   Figure 1. District hierarchy of median assessed value per mu
#   Figure 2. Within-district dispersion (interquartile range) of value per mu
#   Figure 3. The taxable-space frontier: total assessed area by district
#
# Source data : Shanghai_cadastre_V5.xlsx (one row per lot per survey; the
#               French Concession rows are dropped by the district filter)
#               Columns used: year, District, value_per_area_unit (taels/mu),
#               total_area_in_mu.
# Outputs     : JHG_V6_figures/ (PDF, 600-dpi PNG and TIFF per figure, plus
#               the aggregated table behind all three figures as a CSV).
#
# The aggregation reproduces the method of the V5 Python pipeline
# (V5_analysis/01_tables.py). R's default
# quantile() (type 7) is the same method pandas uses, so the IQRs match too.
#
# Packages: readxl, dplyr, tidyr, ggplot2, scales
#   install.packages(c("readxl", "dplyr", "tidyr", "ggplot2", "scales"))
# =============================================================================

library(readxl)
library(dplyr)
library(tidyr)
library(ggplot2)
library(scales)

# ---- 1. Paths ---------------------------------------------------------------
# Set the working directory to the Cadastre_Paper folder, or edit these paths.
src_file <- "Shanghai_cadastre_V5.xlsx"
out_dir  <- "JHG_V6_figures"
dir.create(out_dir, showWarnings = FALSE)

# ---- 2. Parameters ----------------------------------------------------------
survey_years <- c(1903, 1907, 1911, 1916, 1920, 1924, 1930, 1933)

# Fixed district order (used for the legend and colours throughout).
districts <- c("Central", "Northern", "Western", "Eastern")

# Colour-blind-safe palette, with a different point shape per district so the
# figures remain legible when printed in black and white.
dist_colours <- c(Central = "#2a78d6", Northern = "#eb6834",
                  Western = "#1baf7a", Eastern  = "#eda100")
dist_shapes  <- c(Central = 21, Northern = 22, Western = 24, Eastern = 23)

# ---- 3. Read and filter the lot-level data ----------------------------------
lots <- read_excel(src_file) |>
  select(year, District, value_per_area_unit, total_area_in_mu) |>
  filter(year %in% survey_years, District %in% districts)
# Hongkew rows (earlier surveys only) and rows without a district are dropped.

# ---- 4. Aggregate by survey year and district -------------------------------
# Value statistics use only lots that carry a valuation. Area is summed over
# all recorded lots, valued or not (municipal properties were recorded but not
# assessed). Any district-year in which fewer than half the lots carry a value
# is drawn as an open symbol in Figures 1 and 2, with a note under the figure.
# Since the complete 1930 Central schedule was entered in V5 (17 Dec 2026),
# no survey point is partial, so no open symbol or note appears.
panel <- lots |>
  group_by(year, District) |>
  summarise(
    n_lots          = n(),
    n_valued        = sum(!is.na(value_per_area_unit)),
    median_value_mu = median(value_per_area_unit, na.rm = TRUE),
    q1              = quantile(value_per_area_unit, 0.25, na.rm = TRUE),
    q3              = quantile(value_per_area_unit, 0.75, na.rm = TRUE),
    area_mu         = sum(total_area_in_mu, na.rm = TRUE),
    .groups = "drop"
  ) |>
  mutate(
    iqr      = q3 - q1,
    District = factor(District, levels = districts),
    # flag survey points where fewer than half the lots carry a value
    partial  = n_valued < 0.5 * n_lots
  ) |>
  arrange(year, District)

print(panel, n = Inf)
write.csv(panel, file.path(out_dir, "Figures1-3_data.csv"), row.names = FALSE)

# ---- 5. Shared plotting elements --------------------------------------------
# Thousands separator for the y axis (10,000 rather than 1e+04).
lab_thousands <- label_comma(accuracy = 1)

# A plain, journal-friendly theme.
theme_cadastre <- theme_minimal(base_size = 9, base_family = "sans") +
  theme(
    panel.grid.minor   = element_blank(),
    panel.grid.major.x = element_blank(),
    panel.grid.major.y = element_line(colour = "#e4e3df", linewidth = 0.3),
    axis.line          = element_line(colour = "#6b6a64", linewidth = 0.3),
    axis.ticks         = element_line(colour = "#6b6a64", linewidth = 0.3),
    axis.text          = element_text(colour = "#6b6a64"),
    legend.position    = "top",            # works in all ggplot2 versions
    legend.justification = "left",
    legend.margin      = margin(0, 0, 0, 0),
    legend.title       = element_blank(),
    legend.key.height  = unit(9, "pt"),
    legend.text        = element_text(size = 7.5)
  )

# Draws one district time series; `yvar` is the column to plot.
# Direct labels at the right end replace the need to look up the legend.
plot_series <- function(data, yvar, ylab, log_y = FALSE, y_breaks = waiver(),
                        mark_partial = TRUE, label_nudge = NULL) {
  ends <- data |> filter(year == max(survey_years))
  if (!is.null(label_nudge)) {
    ends <- ends |> mutate(nudge = label_nudge[as.character(District)],
                           nudge = replace_na(nudge, 0))
  } else {
    ends$nudge <- 0
  }

  # Points: open (white fill) where the valuation is partial, filled otherwise.
  data <- data |> mutate(fill_col = ifelse(mark_partial & partial, "partial",
                                           as.character(District)))

  p <- ggplot(data, aes(x = year, y = .data[[yvar]],
                        colour = District, group = District)) +
    geom_line(linewidth = 0.7) +
    geom_point(aes(shape = District, fill = fill_col), size = 2, stroke = 0.6) +
    geom_text(data = ends,
              aes(label = District,
                  y = if (log_y) .data[[yvar]] * 10^(nudge) else .data[[yvar]] + nudge),
              hjust = 0, nudge_x = 0.6, size = 2.9, colour = "#1f1f1e",
              show.legend = FALSE) +
    scale_colour_manual(values = dist_colours) +
    scale_shape_manual(values = dist_shapes) +
    scale_fill_manual(values = c(dist_colours, partial = "white"), guide = "none") +
    scale_x_continuous(breaks = survey_years,
                       limits = c(1902, 1938.5), expand = c(0, 0)) +
    labs(x = NULL, y = ylab) +
    guides(colour = guide_legend(override.aes = list(fill = dist_colours))) +
    theme_cadastre

  if (log_y) {
    p <- p + scale_y_log10(breaks = y_breaks, labels = lab_thousands)
  } else {
    p <- p + scale_y_continuous(labels = lab_thousands, limits = c(0, NA),
                                expand = expansion(mult = c(0, 0.05)))
  }
  p
}

# Saves a figure as PDF (vector, for submission), PNG and TIFF (600 dpi).
# 140 x 88 mm is a 1.5-column width; adjust to the journal's specification.
save_fig <- function(plot, name, width = 140, height = 88) {
  ggsave(file.path(out_dir, paste0(name, ".pdf")), plot,
         width = width, height = height, units = "mm", device = cairo_pdf)
  ggsave(file.path(out_dir, paste0(name, ".png")), plot,
         width = width, height = height, units = "mm", dpi = 600, bg = "white")
  ggsave(file.path(out_dir, paste0(name, ".tiff")), plot,
         width = width, height = height, units = "mm", dpi = 600, bg = "white",
         compression = "lzw")
}

# Note added under Figures 1 and 2 only if some survey point is partial.
partial_rows <- panel |> filter(partial)
partial_note <- if (nrow(partial_rows) == 0) NULL else
  paste0("Open symbol: partial valuation (",
         paste0(partial_rows$District, " ", partial_rows$year, ", ",
                partial_rows$n_valued, " of ", partial_rows$n_lots, " lots valued",
                collapse = "; "), ").")

# ---- 6. Figure 1: median assessed value per mu ------------------------------
# Log scale, so that equal vertical distances mean equal proportional change
# and the relative ordering of districts stays readable despite a tenfold rise.
fig1 <- plot_series(panel, "median_value_mu",
                    "Median assessed value per mu (taels, log scale)",
                    log_y = TRUE,
                    y_breaks = c(1000, 2000, 5000, 10000, 20000, 50000, 100000)) +
  labs(caption = partial_note) +
  theme(plot.caption = element_text(size = 6.5, colour = "#6b6a64", hjust = 0))
save_fig(fig1, "Figure1_district_median_value_1903-1933")

# ---- 7. Figure 2: interquartile range of value per mu -----------------------
# Small vertical nudges (in log10 units) keep the end labels from overlapping.
fig2 <- plot_series(panel, "iqr",
                    "Interquartile range of value per mu (taels, log scale)",
                    log_y = TRUE,
                    y_breaks = c(1000, 2000, 5000, 10000, 20000, 50000),
                    label_nudge = c(Western = 0.04, Northern = -0.03)) +
  labs(caption = partial_note) +
  theme(plot.caption = element_text(size = 6.5, colour = "#6b6a64", hjust = 0))
save_fig(fig2, "Figure2_within_district_dispersion_1903-1933")

# ---- 8. Figure 3: total assessed area (the taxable-space frontier) ----------
# Linear scale from zero: here the absolute size of each district's taxable
# territory is the point. The 1930 Central area is complete, so no open symbol.
fig3 <- plot_series(panel, "area_mu", "Assessed area (mu)",
                    log_y = FALSE, mark_partial = FALSE,
                    label_nudge = c(Northern = 250, Central = -250))
save_fig(fig3, "Figure3_taxable_space_frontier_1903-1933")

message("Figures written to ", normalizePath(out_dir))
