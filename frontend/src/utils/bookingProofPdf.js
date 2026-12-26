import { jsPDF } from 'jspdf';
import QRCode from 'qrcode';

const PAGE_WIDTH = 210;
const PAGE_HEIGHT = 297;
const LEFT = 18;
const RIGHT = PAGE_WIDTH - LEFT;
const COLORS = {
  pine: [36, 73, 57],
  clay: [165, 96, 67],
  ink: [42, 46, 40],
  muted: [105, 108, 98],
  rule: [220, 216, 204],
  paper: [250, 248, 242]
};

function printable(value) {
  if (value === null || value === undefined || value === '') return 'Not recorded';
  if (Array.isArray(value)) return value.length ? value.join(', ') : 'Not recorded';
  return String(value);
}

function addHeader(doc, page) {
  doc.setFillColor(...COLORS.paper);
  doc.rect(0, 0, PAGE_WIDTH, PAGE_HEIGHT, 'F');
  doc.setTextColor(...COLORS.pine);
  doc.setFont('helvetica', 'bold');
  doc.setFontSize(13);
  doc.text('TRAVELMATE', LEFT, 17);
  doc.setFont('helvetica', 'normal');
  doc.setFontSize(7);
  doc.setCharSpace(1.3);
  doc.text('AI', LEFT + 34, 17);
  doc.setCharSpace(0);
  doc.setDrawColor(...COLORS.rule);
  doc.setLineWidth(0.35);
  doc.line(LEFT, 23, RIGHT, 23);
  doc.setTextColor(...COLORS.muted);
  doc.setFontSize(7);
  doc.text(`BOOKING PROOF  |  ${page} / 2`, RIGHT, 18, { align: 'right' });
}

function addSectionTitle(doc, title, y) {
  doc.setTextColor(...COLORS.clay);
  doc.setFont('helvetica', 'bold');
  doc.setFontSize(8);
  doc.setCharSpace(0.6);
  doc.text(title.toUpperCase(), LEFT, y);
  doc.setCharSpace(0);
  doc.setDrawColor(...COLORS.rule);
  doc.line(LEFT, y + 3, RIGHT, y + 3);
  return y + 9;
}

function addRows(doc, rows, startY, options = {}) {
  const labelWidth = options.labelWidth || 48;
  const valueX = LEFT + labelWidth;
  const valueWidth = RIGHT - valueX;
  let y = startY;

  rows.forEach(([label, value]) => {
    const valueLines = doc.splitTextToSize(printable(value), valueWidth);
    const rowHeight = Math.max(7, valueLines.length * 4.1 + 2);
    doc.setFont('helvetica', 'normal');
    doc.setFontSize(8);
    doc.setTextColor(...COLORS.muted);
    doc.text(label, LEFT, y);
    doc.setFont('helvetica', 'normal');
    doc.setTextColor(...COLORS.ink);
    doc.text(valueLines, valueX, y);
    y += rowHeight;
  });

  return y;
}

function formatDate(value) {
  if (!value) return 'Not recorded';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return printable(value);
  return new Intl.DateTimeFormat('en-IN', {
    day: 'numeric',
    month: 'long',
    year: 'numeric'
  }).format(date);
}

export async function downloadBookingProof(data) {
  const verification = {
    bookingId: printable(data.bookingId),
    destination: printable(data.destination),
    travelDate: printable(data.travelDate),
    travelers: data.travelers,
    status: printable(data.bookingStatus)
  };
  const qrCode = await QRCode.toDataURL(JSON.stringify(verification), {
    errorCorrectionLevel: 'M',
    margin: 1,
    width: 240,
    color: { dark: '#244939', light: '#faf8f2' }
  });

  const doc = new jsPDF({ unit: 'mm', format: 'a4', compress: false });
  addHeader(doc, 1);

  doc.setTextColor(...COLORS.pine);
  doc.setFont('helvetica', 'bold');
  doc.setFontSize(19);
  doc.text('Booking confirmed', LEFT, 38);
  doc.setTextColor(...COLORS.clay);
  doc.setFont('helvetica', 'bold');
  doc.setFontSize(8);
  doc.text('CONFIRMED / DEMO', LEFT, 45);
  doc.setTextColor(...COLORS.muted);
  doc.setFont('helvetica', 'normal');
  doc.setFontSize(8);
  doc.text(`Booking reference  ${printable(data.bookingId)}`, LEFT, 53);
  doc.text(`Booking date  ${formatDate(data.bookingDate)}`, LEFT, 59);
  doc.addImage(qrCode, 'PNG', RIGHT - 31, 29, 31, 31);
  doc.setFontSize(6.5);
  doc.text('SCAN TO VERIFY', RIGHT - 15.5, 63, { align: 'center' });

  doc.setTextColor(...COLORS.ink);
  doc.setFont('helvetica', 'bold');
  doc.setFontSize(17);
  doc.text(`${printable(data.origin)}  to  ${printable(data.destination)}`, LEFT, 78, {
    maxWidth: PAGE_WIDTH - LEFT * 2
  });

  let y = addSectionTitle(doc, 'Your journey', 89);
  y = addRows(doc, [
    ['Travel date', printable(data.travelDate)],
    ['Duration', printable(data.duration)],
    ['Travelers', printable(data.travelers)],
    ['Trip plan', printable(data.planName)],
    ['Trip type & preferences', printable(data.preferences)]
  ], y);

  y = addSectionTitle(doc, 'Transport', y + 3);
  addRows(doc, [
    ['Transport', [data.transportName, data.transportType].filter(Boolean).join(' / ')],
    ['Route', `${printable(data.transportOrigin)} to ${printable(data.transportDestination)}`],
    ['Departure', printable(data.departure)],
    ['Arrival', printable(data.arrival)],
    ['Travel duration', printable(data.transportDuration)],
    ['Seat numbers', printable(data.seats)],
    ['Price per traveler', printable(data.transportUnitPrice)],
    ['Transport total', printable(data.transportTotal)]
  ], y);

  doc.setDrawColor(...COLORS.rule);
  doc.line(LEFT, 282, RIGHT, 282);
  doc.setTextColor(...COLORS.muted);
  doc.setFont('helvetica', 'normal');
  doc.setFontSize(7);
  doc.text('Keep this document with your trip details.', LEFT, 288);

  doc.addPage();
  addHeader(doc, 2);

  y = addSectionTitle(doc, 'Your stay', 36);
  y = addRows(doc, [
    ['Hotel', printable(data.hotelName)],
    ['Location', printable(data.hotelLocation)],
    ['Check-in', printable(data.checkIn)],
    ['Check-out', printable(data.checkOut)],
    ['Room type', printable(data.roomName)],
    ['Rooms', printable(data.rooms)],
    ['Nights', printable(data.nights)],
    ['Price per room / night', printable(data.hotelUnitPrice)],
    ['Hotel total', printable(data.hotelTotal)]
  ], y);

  y = addSectionTitle(doc, 'Payment', y + 3);
  y = addRows(doc, [
    ['Payment status', printable(data.paymentStatus)],
    ['Payment method', printable(data.paymentMethod)],
    ['Payment reference', printable(data.paymentReference)],
    ['Payment date', formatDate(data.paymentDate)]
  ], y);

  y = addSectionTitle(doc, 'Price breakdown', y + 3);
  y = addRows(doc, [
    ['Accommodation', printable(data.hotelTotal)],
    ['Transport', printable(data.transportTotal)]
  ], y);
  doc.setFillColor(...COLORS.pine);
  doc.rect(LEFT, y + 1, RIGHT - LEFT, 14, 'F');
  doc.setTextColor(255, 255, 255);
  doc.setFont('helvetica', 'bold');
  doc.setFontSize(9);
  doc.text('FINAL TOTAL', LEFT + 4, y + 10);
  doc.setFontSize(12);
  doc.text(printable(data.total), RIGHT - 4, y + 10, { align: 'right' });

  const disclosureY = Math.min(y + 25, 263);
  doc.setFillColor(242, 232, 221);
  doc.rect(LEFT, disclosureY, RIGHT - LEFT, 20, 'F');
  doc.setTextColor(112, 75, 60);
  doc.setFont('helvetica', 'bold');
  doc.setFontSize(7.5);
  doc.text('DEMO PAYMENT & BOOKING DISCLOSURE', LEFT + 4, disclosureY + 6);
  doc.setFont('helvetica', 'normal');
  doc.setFontSize(7);
  doc.text(
    'This is a simulated TravelMate AI booking. No real hotel, transport or payment reservation has been created, and no real money was charged.',
    LEFT + 4,
    disclosureY + 11,
    { maxWidth: RIGHT - LEFT - 8 }
  );
  doc.setDrawColor(...COLORS.rule);
  doc.line(LEFT, 282, RIGHT, 282);
  doc.setTextColor(...COLORS.muted);
  doc.setFont('helvetica', 'normal');
  doc.setFontSize(7);
  doc.text('Verification QR contains booking ID, destination, travel date, traveler count and confirmation status only.', LEFT, 288);

  doc.save(`TravelMate-booking-${String(data.bookingId).replace(/[^a-zA-Z0-9-]/g, '')}.pdf`);
}
