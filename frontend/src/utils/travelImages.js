const destinationImages = [
  'photo-1464822759023-fed622ff2c3b',
  'photo-1470770841072-f978cf4d019e',
  'photo-1500530855697-b586d89ba3ee'
];

export function getDestinationImage(destination, fallbackIndex = 0) {
  const name = String(destination || '').toLowerCase();
  if (/\b(kerala|munnar|wayanad|kochi|alleppey|ooty|coimbatore|kodaikanal)\b/.test(name)) {
    return 'https://images.unsplash.com/photo-1602216056096-3b40cc0c9944?auto=format&fit=crop&w=1400&q=84';
  }

  const image = destinationImages[Math.abs(fallbackIndex) % destinationImages.length];
  return `https://images.unsplash.com/${image}?auto=format&fit=crop&w=1400&q=84`;
}

export function getHotelImage(index = 0) {
  const images = [
    'photo-1602002418082-a4443e081dd1',
    'photo-1571896349842-33c89424de2d',
    'photo-1542314831-068cd1dbfeeb',
    'photo-1566073771259-6a8506099945'
  ];
  return `https://images.unsplash.com/${images[Math.abs(index) % images.length]}?auto=format&fit=crop&w=1400&q=84`;
}
