import './dropdown.css';

export interface SelectOption { value: string; label: string }

/**
 * The one select ("dropdown list") in the app. Use this instead of a bare <select>.
 * The field and its animated option list are styled in ./dropdown.css and the page stylesheet.
 */
export default function Select(
  { id, label, value, options, onChange, className }:
  { id: string; label: string; value: string; options: SelectOption[]; onChange: (value: string) => void; className?: string },
) {
  return (
    <label className={className} htmlFor={id}>
      {label}
      <select id={id} value={value} onChange={(ev) => onChange(ev.target.value)}>
        {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
      </select>
    </label>
  );
}
