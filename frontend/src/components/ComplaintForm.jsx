
import { useEffect, useState } from "react";
import {
  createComplaint,
  getComplaintOptions,
} from "../services/complaint";

function ComplaintForm({ onCreated }) {
  const [options, setOptions] = useState({
    categories: [],
    locations: [],
  });

  const [form, setForm] = useState({
    title: "",
    description: "",
    category_id: "",
    location_id: "",
  });

  const [loadingOptions, setLoadingOptions] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    async function loadOptions() {
      try {
        const data = await getComplaintOptions();
        setOptions(data);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoadingOptions(false);
      }
    }

    loadOptions();
  }, []);

  function handleChange(event) {
    const { name, value } = event.target;

    setForm((previous) => ({
      ...previous,
      [name]: value,
    }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSuccess("");

    setSubmitting(true);

    try {
      await createComplaint({
        title: form.title.trim(),
        description: form.description.trim(),
        category_id: Number(form.category_id),
        location_id: Number(form.location_id),
      });

      setForm({
        title: "",
        description: "",
        category_id: "",
        location_id: "",
      });

      setSuccess("Complaint submitted successfully.");
      await onCreated();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  if (loadingOptions) {
    return <p>Loading complaint options...</p>;
  }

  return (
    <section className="complaint-form-section">
      <h2>Submit a Complaint</h2>

      {error && <p role="alert">{error}</p>}
      {success && <p role="status">{success}</p>}

      <form onSubmit={handleSubmit}>
        <label htmlFor="title">Title</label>
        <input
          id="title"
          name="title"
          value={form.title}
          onChange={handleChange}
          minLength={5}
          maxLength={150}
          required
        />

        <label htmlFor="description">Description</label>
        <textarea
          id="description"
          name="description"
          value={form.description}
          onChange={handleChange}
          minLength={10}
          required
          rows={4}
        />

        <label htmlFor="category_id">Category</label>
        <select
          id="category_id"
          name="category_id"
          value={form.category_id}
          onChange={handleChange}
          required
        >
          <option value="">Select category</option>
          {options.categories.map((category) => (
            <option
              key={category.category_id}
              value={category.category_id}
            >
              {category.category_name}
            </option>
          ))}
        </select>

        <label htmlFor="location_id">Location</label>
        <select
          id="location_id"
          name="location_id"
          value={form.location_id}
          onChange={handleChange}
          required
        >
          <option value="">Select location</option>
          {options.locations.map((location) => (
            <option
              key={location.location_id}
              value={location.location_id}
            >
              {location.location_name}
            </option>
          ))}
        </select>

        <button type="submit" disabled={submitting}>
          {submitting ? "Submitting..." : "Submit Complaint"}
        </button>
      </form>
    </section>
  );
}

export default ComplaintForm;
