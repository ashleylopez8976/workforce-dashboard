const filterForm = document.querySelector(".filter-form");

if (filterForm) {
  const dropdowns = filterForm.querySelectorAll("select");

  dropdowns.forEach((dropdown) => {
    dropdown.addEventListener("change", () => {
      filterForm.requestSubmit();
    });
  });

  filterForm.querySelector(".apply-button").hidden = true;
}