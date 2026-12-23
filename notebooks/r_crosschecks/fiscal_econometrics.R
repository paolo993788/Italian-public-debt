# Data and figures of fiscal_econometrics_r.ipynb.

# ------------------------------------------------------------------------------------ Eurostat

# A dataset of the dissemination API (JSON-stat 2.0) as a long table: one column for each dimension,
# the value and the year. The filters select the codes, e.g. geo = "IT".
eurostat <- function(dataset, ...) {
  filters <- list(...)
  codes <- paste0(rep(names(filters), lengths(filters)), "=", unlist(filters))
  url <- paste0(
    "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/", dataset, "?",
    paste(c("format=JSON", "lang=EN", codes), collapse = "&")
  )
  tag <- gsub("[^A-Za-z0-9]+", "_", paste(codes, collapse = "_"))
  json <- fromJSON(cached_download(url, paste0(dataset, "_", tag, ".json")), simplifyVector = FALSE)
  dimensions <- unlist(json$id)
  sizes <- unlist(json$size)
  values <- unlist(json$value)  # named by position, from zero, the last dimension changing first
  position <- as.integer(names(values))
  strides <- rev(cumprod(c(1, rev(sizes)))[seq_along(sizes)])
  columns <- lapply(seq_along(dimensions), function(i) {
    index <- unlist(json$dimension[[dimensions[i]]]$category$index)
    names(sort(index))[(position %/% strides[i]) %% sizes[i] + 1]
  })
  table <- as.data.frame(setNames(columns, dimensions))
  table$value <- as.numeric(values)
  table$year <- as.integer(substr(table$time, 1, 4))
  table
}

# Values of a table in the given years, for one code of each dimension in the filters.
series <- function(table, years, ...) {
  filters <- list(...)
  for (dimension in names(filters)) table <- table[table[[dimension]] == filters[[dimension]], ]
  table$value[match(years, table$year)]
}

# Value of the year before.
previous <- function(x) c(NA, x[-length(x)])

# ------------------------------------------------------------------------------------ figures

decades <- scale_x_continuous(expand = c(0, 0.3), breaks = seq(1995, 2025, 5))
zero_line <- geom_hline(yintercept = 0, colour = INK[["axis"]], linewidth = 0.4)

# Output gap estimated in R (thick line) and in Python (thin line), % of potential GDP.
plot_output_gap <- function(year, r, python) {
  engines <- c("R (mFilter)", "Python (public_debt)")
  lines <- data.frame(
    year = rep(year, 2),
    gap = 100 * c(r, python),
    source = factor(rep(engines, each = length(year)), levels = engines)
  )
  low <- which.min(r)
  ggplot(lines, aes(year, gap, colour = source, linewidth = source, alpha = source)) +
    zero_line +
    geom_line() +
    scale_colour_manual(values = COLORS[2:1]) +
    scale_linewidth_manual(values = c(3, 0.6)) +
    scale_alpha_manual(values = c(0.45, 1)) +
    decades +
    scale_y_continuous(breaks = seq(-20, 20, 2), labels = percent) +
    labs(
      title = sprintf(
        "R and Python estimate the same output gap: \u2212%.1f%% at its lowest, in %d",
        -100 * r[low], year[low]
      ),
      subtitle = paste(
        "Output gap of the Italian economy, % of potential GDP;",
        "Hodrick\u2013Prescott filter, \u03bb = 100"
      ),
      x = NULL, y = NULL
    )
}

# Primary balance, % of GDP, with the mean of each regime (columns from, to and mean).
plot_regimes <- function(year, balance, regimes) {
  labels <- sprintf("%d\u2013%d\n%s%%", regimes$from, regimes$to, signed(regimes$mean))
  spans <- transform(regimes, label = labels, from = from - 0.45, to = to + 0.45)
  ggplot(data.frame(year, balance)) +
    geom_col(aes(year, balance), fill = COLORS[1], alpha = 0.35, width = 0.7) +
    zero_line +
    geom_segment(
      aes(x = from, xend = to, y = mean, yend = mean),
      data = spans, colour = INK[["title"]], linewidth = 1
    ) +
    geom_text(
      aes(x = (from + to) / 2, y = max(balance) + 0.5, label = label),
      data = spans, vjust = 0, lineheight = 1, size = 3.1, colour = INK[["title"]]
    ) +
    decades +
    scale_y_continuous(
      breaks = seq(-20, 20, 2), labels = percent, expand = expansion(mult = c(0.05, 0.12))
    ) +
    labs(
      title = sprintf(
        "The primary balance has gone through %d regimes since %d", nrow(spans), min(year)
      ),
      subtitle = paste(
        "Primary balance, % of GDP (bars), and its mean in each regime (lines);",
        "Bai\u2013Perron breaks chosen by BIC"
      ),
      x = NULL, y = NULL
    )
}
