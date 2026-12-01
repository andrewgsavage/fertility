# Later Births

```{warning}
This page was written by AI and has not been fully reviewed. Check figures and claims against the linked sources.
```

Following birth cohorts shows whether women who have fewer births when young go on to have them later. Calendar years can't show this, as each year mixes women from different cohorts. The trends between cohorts are described on [Historic Trends](historic-trends), and the same rates by calendar year are on [Conditional ASFR](cond-asfr).

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<style>
  .range-slider-wrap { position: relative; height: 32px; max-width: 500px; }
  .range-slider-wrap input[type="range"] { position: absolute; width: 100%; pointer-events: none; }
  .range-slider-wrap input[type="range"]::-webkit-slider-thumb { pointer-events: auto; }
  .range-slider-wrap input[type="range"]::-moz-range-thumb { pointer-events: auto; }
</style>
<p>
  <label style="font: inherit;">
    Cohort: <b id="later-births-range-label">1883–2010</b>
    <div class="range-slider-wrap">
      <input id="later-births-min" type="range" min="1883" max="2010" value="1883">
      <input id="later-births-max" type="range" min="1883" max="2010" value="2010">
    </div>
  </label>
</p>
<iframe id="asfr-uk-frame" src="../_static/hfd/asfr_uk.html" style="width: 100%; aspect-ratio: 16 / 7; height: auto; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
<iframe id="cond-asfr-cohort-frame" src="../_static/ons/cond_asfr_uk_ons_cohort.html" style="width: 100%; aspect-ratio: 11 / 6; height: auto; display: block; border: 1px solid var(--color-background-border); margin-top: 8px;" loading="lazy"></iframe>
<iframe id="cumulative-cohort-frame" src="../_static/ons/cond_asfr_uk_ons_cumulative.html" style="width: 100%; aspect-ratio: 11 / 6; height: auto; display: block; border: 1px solid var(--color-background-border); margin-top: 8px;" loading="lazy"></iframe>
<script>
  (function () {
    var frameIds = ["asfr-uk-frame", "cond-asfr-cohort-frame", "cumulative-cohort-frame"];
    var minInput = document.getElementById("later-births-min");
    var maxInput = document.getElementById("later-births-max");
    var label = document.getElementById("later-births-range-label");

    function applyRange() {
      var lo = Math.min(parseInt(minInput.value), parseInt(maxInput.value));
      var hi = Math.max(parseInt(minInput.value), parseInt(maxInput.value));
      label.textContent = lo + "–" + hi;
      frameIds.forEach(function (id) {
        var win = document.getElementById(id).contentWindow;
        if (win && win.setRange) win.setRange(lo, hi);
      });
    }

    minInput.addEventListener("input", applyRange);
    maxInput.addEventListener("input", applyRange);
  })();
</script>
```
:::

:::{tab-item} Notes
```{note}
HFD. Human Fertility Database. Max Planck Institute for Demographic Research (Germany)
and Vienna Institute of Demography (Austria). Available at [www.humanfertility.org](https://www.humanfertility.org/).
Data downloaded on 2026-07-13.

Plain ASFRs (all birth orders combined) for England & Wales are published by HFD directly. The conditional and cumulative rates by birth order are reconstructed from the ONS data below, as HFD has no such tables for the UK.
```

```{note}
Office for National Statistics, "Childbearing for women born in different years,
England and Wales", Table 3 (percentage of women by number of live-born children, by
age and year of birth). Available at
[ons.gov.uk](https://www.ons.gov.uk/peoplepopulationandcommunity/birthsdeathsandmarriages/conceptionandfertilityrates/datasets/childbearingforwomenbornindifferentyearsreferencetable).
```
:::

::::
