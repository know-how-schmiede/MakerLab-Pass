// Filter programme choices by faculty and clear a selection on organisation changes.
for (const checkbox of document.querySelectorAll('.permission-check input:not(:disabled)')) {
  checkbox.addEventListener('change', () => {
    checkbox.nextElementSibling.textContent = checkbox.checked ? 'Allowed' : 'Not allowed';
  });
}
for (const form of document.forms) {
  if (form.hasAttribute('data-account-filters')) continue;
  const units = form.elements.namedItem('organization_unit_id');
  const programs = form.elements.namedItem('study_program_id');
  const group = form.elements.namedItem('person_group');
  if (!units || !programs || !group) continue;
  function update(reset = false) {
    const faculty = units.selectedOptions[0]?.dataset.kind === 'faculty';
    if (reset) programs.value = '';
    programs.closest('label').hidden = !faculty;
    programs.disabled = !faculty;
    programs.required = faculty && group.value === 'student';
    for (const option of programs.options) {
      option.hidden = Boolean(option.value && option.dataset.faculty !== units.value);
      option.disabled = option.hidden;
    }
    if (programs.selectedOptions[0]?.disabled) programs.value = '';
  }
  units.addEventListener('change', () => update(true));
  group.addEventListener('change', () => update());
  update();
}

for (const form of document.querySelectorAll('form[data-account-filters]')) {
  const group = form.elements.namedItem('person_group');
  const units = form.elements.namedItem('organization_unit_id');
  const programs = form.elements.namedItem('study_program_id');
  function updateFilters(resetProgram = false) {
    const student = group.value === 'student';
    programs.closest('label').hidden = !student;
    programs.disabled = !student;
    if (!student || resetProgram) programs.value = '';
    for (const option of programs.options) {
      option.hidden = Boolean(option.value && units.value && option.dataset.faculty !== units.value);
      option.disabled = option.hidden;
    }
    if (programs.selectedOptions[0]?.disabled) programs.value = '';
  }
  group.addEventListener('change', () => updateFilters());
  units.addEventListener('change', () => updateFilters(true));
  updateFilters();
}

for (const form of document.forms) {
  const method = form.elements.namedItem('creation_method');
  if (!method) continue;
  const manual = form.querySelector('[data-manual-creation]');
  const invitation = form.querySelector('[data-email-invitation]');
  function updateCreationMethod() {
    const direct = method.value === 'manual';
    manual.hidden = !direct;
    manual.disabled = !direct;
    for (const field of manual.querySelectorAll('input[type=password]')) field.required = direct;
    invitation.hidden = direct;
    form.querySelector('button').textContent = direct ? 'Create user' : 'Send invitation';
  }
  method.addEventListener('change', updateCreationMethod);
  updateCreationMethod();
}
