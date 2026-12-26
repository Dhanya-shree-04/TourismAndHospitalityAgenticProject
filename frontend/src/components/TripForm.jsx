export default function TripForm({ formData, onChange, onSubmit, statusMessage }) {
  const handleInputChange = (event) => {
    const { name, value } = event.target;
    onChange(name, value);
  };

  return (
    <form className="trip-form" onSubmit={onSubmit}>
      <div className="field-grid">
        <div className="field-group">
          <label htmlFor="from">From</label>
          <input
            id="from"
            name="from"
            type="text"
            value={formData.from}
            onChange={handleInputChange}
            placeholder="e.g. Chennai"
          />
        </div>

        <div className="field-group">
          <label htmlFor="destination">Destination</label>
          <input
            id="destination"
            name="destination"
            type="text"
            value={formData.destination}
            onChange={handleInputChange}
            placeholder="e.g. Kerala"
          />
        </div>

        <div className="field-group">
          <label htmlFor="travelDate">Travel Date</label>
          <input
            id="travelDate"
            name="travelDate"
            type="date"
            value={formData.travelDate}
            onChange={handleInputChange}
          />
        </div>

        <div className="field-group">
          <label htmlFor="duration">Duration</label>
          <input
            id="duration"
            name="duration"
            type="text"
            value={formData.duration}
            onChange={handleInputChange}
            placeholder="e.g. 3 days"
          />
        </div>

        <div className="field-group">
          <label htmlFor="travelers">Number of Travelers</label>
          <input
            id="travelers"
            name="travelers"
            type="number"
            min="1"
            value={formData.travelers}
            onChange={handleInputChange}
            placeholder="3"
          />
        </div>

        <div className="field-group">
          <label htmlFor="budget">Budget</label>
          <input
            id="budget"
            name="budget"
            type="text"
            value={formData.budget}
            onChange={handleInputChange}
            placeholder="e.g. ₹15000"
          />
        </div>

        <div className="field-group full-width">
          <label htmlFor="preferences">Travel Preferences</label>
          <textarea
            id="preferences"
            name="preferences"
            value={formData.preferences}
            onChange={handleInputChange}
            placeholder="Nature, culture, sightseeing, relaxing, adventure..."
            rows="3"
          />
        </div>

        <div className="field-group">
          <label htmlFor="transportPreference">Transport Preference</label>
          <select
            id="transportPreference"
            name="transportPreference"
            value={formData.transportPreference}
            onChange={handleInputChange}
          >
            <option>Bus</option>
            <option>Train</option>
            <option>Flight</option>
            <option>Car</option>
            <option>Bike</option>
          </select>
        </div>

        <div className="field-group">
          <label htmlFor="hotelPreference">Hotel Preference</label>
          <select
            id="hotelPreference"
            name="hotelPreference"
            value={formData.hotelPreference}
            onChange={handleInputChange}
          >
            <option>Budget</option>
            <option>Comfortable</option>
            <option>Premium</option>
          </select>
        </div>

        <div className="field-group full-width">
          <label htmlFor="specialRequirements">Special Requirements</label>
          <textarea
            id="specialRequirements"
            name="specialRequirements"
            value={formData.specialRequirements}
            onChange={handleInputChange}
            placeholder="Any specific needs or preferences?"
            rows="3"
          />
        </div>
      </div>

      <div className="form-actions">
        <button type="submit" className="primary-btn planner-submit">
          Generate My Trip Plans
        </button>
      </div>

      {statusMessage ? <div className="status-message">{statusMessage}</div> : null}
    </form>
  );
}
