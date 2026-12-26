import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import ChatMessage from '../components/ChatMessage';
import Header from '../components/Header';
import AsyncJourneyMap from '../components/AsyncJourneyMap';
import { generateTripPlan } from '../services/api';
import { readGeneratedPlanResponse, saveGeneratedPlanResponse } from '../utils/planData';
import { extractTrafficRoute, routeMatchesLocations } from '../utils/journeyMapData';

const initialDestination = new URLSearchParams(window.location.search).get('destination') || '';

const QUESTION_SEQUENCE = [
  { key: 'from', question: 'Where are you travelling from?', choices: null },
  { key: 'destination', question: 'Where would you like to go?', choices: null },
  { key: 'travelDate', question: 'When do you want to travel?', choices: null },
  { key: 'duration', question: 'How many days will you be travelling?', choices: null },
  { key: 'travelers', question: 'How many people are travelling?', choices: null },
  { key: 'budget', question: "What's your total budget for the trip?", choices: null },
  {
    key: 'transport',
    question: 'Which transport do you prefer?',
    choices: ['Bus', 'Train', 'Flight', 'Car', 'Bike']
  },
  {
    key: 'hotel',
    question: 'What type of hotel do you prefer?',
    choices: ['Budget', 'Comfortable', 'Premium']
  },
  {
    key: 'preferences',
    question: 'What kind of experience do you prefer?',
    choices: ['Fun', 'Relaxing', 'Adventure', 'Family', 'Friends']
  },
  {
    key: 'specialRequirements',
    question: 'Any special requirements?',
    choices: null
  }
];

const initialTripData = {
  from: '',
  destination: '',
  travelDate: '',
  duration: '',
  travelers: '',
  budget: '',
  preferences: '',
  transport: '',
  hotel: '',
  specialRequirements: ''
};

const hasValue = (value) => value !== null && value !== undefined && String(value).trim() !== '';

const normalizeText = (value) => String(value ?? '').trim();
const numberWords = {
  one: 1,
  two: 2,
  three: 3,
  four: 4,
  five: 5,
  six: 6,
  seven: 7,
  eight: 8,
  nine: 9,
  ten: 10,
  eleven: 11,
  twelve: 12
};
const parseCount = (value) => String(numberWords[value.toLowerCase()] ?? value);

const mergeTripData = (currentData, extractedData) => {
  const merged = { ...currentData };

  Object.entries(extractedData).forEach(([key, value]) => {
    if (hasValue(value)) {
      merged[key] = value;
    }
  });

  return merged;
};

const mapTransport = (value) => {
  const normalized = normalizeText(value).toLowerCase();
  if (!normalized) {
    return '';
  }

  const explicitMatches = [
    { keys: ['bus', 'coach', 'travelling by bus', 'travel by bus'], label: 'Bus' },
    { keys: ['train', 'rail', 'railway', 'travel by train'], label: 'Train' },
    { keys: ['flight', 'airplane', 'air travel', 'by flight'], label: 'Flight' },
    { keys: ['car', 'drive', 'self-drive', 'by car'], label: 'Car' },
    { keys: ['bike', 'motorcycle', 'scooter', 'by bike'], label: 'Bike' }
  ];

  const match = explicitMatches.find(({ keys }) => keys.some((key) => normalized.includes(key)));
  return match ? match.label : '';
};

const mapHotel = (value) => {
  const normalized = normalizeText(value);
  if (!normalized) {
    return '';
  }

  const lower = normalized.toLowerCase();

  if (/^budget$/i.test(normalized)) {
    return 'Budget';
  }
  if (/^comfortable$/i.test(normalized)) {
    return 'Comfortable';
  }
  if (/^premium$/i.test(normalized)) {
    return 'Premium';
  }

  const explicitMatches = [
    { keys: ['budget hotel', 'budget stay', 'budget accommodation', 'cheap hotel'], label: 'Budget' },
    { keys: ['comfortable hotel', 'comfortable stay', 'mid-range hotel'], label: 'Comfortable' },
    { keys: ['premium hotel', 'luxury hotel', 'premium stay'], label: 'Premium' }
  ];

  const match = explicitMatches.find(({ keys }) => keys.some((key) => lower.includes(key)));
  return match ? match.label : '';
};

const mapPreferences = (value) => {
  const normalized = normalizeText(value);
  if (!normalized) {
    return '';
  }

  const lowercase = normalized.toLowerCase();
  if (/with\s+\d+\s+friends?/i.test(normalized)) {
    return '';
  }

  if (lowercase.includes('relax') || lowercase.includes('relaxing')) {
    return 'Relaxing';
  }
  if (lowercase.includes('adventure')) {
    return 'Adventure';
  }
  if (lowercase.includes('family')) {
    return 'Family';
  }
  if (lowercase.includes('friends') && /(?:trip|experience|looking for|prefer|want)/i.test(lowercase)) {
    return 'Friends';
  }
  if (lowercase.includes('fun')) {
    return 'Fun';
  }

  return '';
};

const parseBudget = (value) => {
  const text = normalizeText(value);
  if (!text) {
    return '';
  }

  const patterns = [
    /(?:budget(?:\s+of)?|total\s+budget|my\s+budget|budget\s+is|budget:?)\s*(?:inr|rs|₹)?\s*(\d[\d,]*(?:\.\d+)?)/i,
    /(?:₹|inr|rs)\s*(\d[\d,]*(?:\.\d+)?)/i,
    /(\d[\d,]*(?:\.\d+)?)(?=\s*(?:rupees|rs|inr|₹|budget))/i
  ];

  for (const pattern of patterns) {
    const match = text.match(pattern);
    if (match) {
      return match[1].replace(/,/g, '');
    }
  }

  return '';
};

const parseTravelers = (value) => {
  const text = normalizeText(value);
  const count = '(\\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)';

  const friendMatch = text.match(new RegExp(`(?:with|for)\\s+${count}\\s+friends?`, 'i'));
  if (friendMatch) {
    return String(Number(parseCount(friendMatch[1])) + 1);
  }

  const peopleMatch = text.match(new RegExp(`(?:with|for)\\s+${count}\\s+(?:people|persons|travelers|travellers)`, 'i'));
  if (peopleMatch) {
    return parseCount(peopleMatch[1]);
  }

  const directMatch = text.match(new RegExp(`(?:^|\\s)${count}\\s+(?:people|persons|travelers|travellers)(?:\\s|$)`, 'i'));
  if (directMatch) {
    return parseCount(directMatch[1]);
  }

  return '';
};

const parseDate = (value) => {
  const text = normalizeText(value);
  if (!text) {
    return '';
  }

  const directPatterns = [
    /\b(\d{1,2}\s+[A-Za-z]+\s+\d{4})\b/i,
    /\b(\d{1,2}\s+[A-Za-z]+\s+\d{2,4})\b/i,
    /\b([A-Za-z]+\s+\d{1,2},\s+\d{4})\b/i,
    /\b(\d{1,2}(?:st|nd|rd|th)?\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)(?:\s+\d{2,4})?)\b/i,
    /\b((?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{1,2}(?:st|nd|rd|th)?(?:,\s+\d{2,4})?)\b/i,
    /\b(\d{4}-\d{2}-\d{2})\b/
  ];

  for (const pattern of directPatterns) {
    const match = text.match(pattern);
    if (match) {
      return match[1];
    }
  }

  const prefixedMatch = text.match(/(?:on|for|travel(?:ing)? on|date|dated)\s+([A-Za-z]+\s+\d{1,2},\s+\d{4}|\d{1,2}\s+[A-Za-z]+\s+\d{4}|\d{4}-\d{2}-\d{2}|\d{1,2}\s+[A-Za-z]+\s+\d{2,4})/i);
  if (prefixedMatch) {
    return prefixedMatch[1];
  }

  return '';
};

const parseDuration = (value) => {
  const text = normalizeText(value);
  if (!text) {
    return '';
  }

  const count = '(\\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)';
  const match = text.match(new RegExp(`(?:for|lasting|stay(?:ing)?\\s+for)?\\s*${count}\\s+days?`, 'i'));
  if (match) {
    return parseCount(match[1]);
  }

  return '';
};

const parseSpecialRequirements = (value) => {
  const text = normalizeText(value).toLowerCase();
  if (!text) {
    return '';
  }

  if (['none', 'no', 'no special requirements', 'no special requirement', 'nothing', 'n/a', 'na'].includes(text)) {
    return 'none';
  }

  if (text.includes('vegetarian')) {
    return 'Vegetarian meals';
  }
  if (text.includes('vegan')) {
    return 'Vegan meals';
  }
  if (text.includes('wheelchair')) {
    return 'Wheelchair access';
  }
  if (text.includes('carer') || text.includes('assistance')) {
    return 'Accessibility support';
  }
  if (text.includes('special requirement') || text.includes('special requirements') || text.includes('dietary') || text.includes('allergy')) {
    return normalizeText(value);
  }

  return '';
};

export const extractTripDataFromMessage = (message) => {
  const text = normalizeText(message);
  if (!text) {
    return {};
  }

  const lowerText = text.toLowerCase();
  const extracted = {};

  const routeMatch = text.match(/\bfrom\s+([A-Za-z][A-Za-z\s.'-]*?)\s+to\s+([A-Za-z][A-Za-z\s.'-]*?)(?=\s+(?:on|for|with|by|budget|in|and|lasting|for\s+\d+)|[,.!?]|$)/i);
  if (routeMatch) {
    extracted.from = routeMatch[1].trim();
    extracted.destination = routeMatch[2].trim();
  }

  const destinationMatch = text.match(/(?:go to|travel to|traveling to|visit|heading to|want to go to)\s+([A-Za-z][A-Za-z\s.'-]+?)(?=\s+(?:from|for|with|on|by|budget|in|and|$))/i);
  if (!hasValue(extracted.destination) && destinationMatch) {
    extracted.destination = destinationMatch[1].trim();
  }

  if (!hasValue(extracted.destination) && /\b(?:ooty|goa|mysore|manali|delhi|mumbai|bangalore|chennai|pune|jaipur|kerala|shimla|leh|ladakh|agra|kashmir)\b/i.test(text)) {
    const knownDestination = text.match(/\b(?:ooty|goa|mysore|manali|delhi|mumbai|bangalore|chennai|pune|jaipur|kerala|shimla|leh|ladakh|agra|kashmir)\b/i);
    if (knownDestination) {
      extracted.destination = knownDestination[0];
    }
  }

  const fromMatch = text.match(/from\s+([A-Za-z][A-Za-z\s.'-]+?)(?=\s+(?:to|for|with|on|by|budget|in|and|$))/i);
  if (fromMatch) {
    extracted.from = fromMatch[1].trim();
  }

  const date = parseDate(text);
  if (date) {
    extracted.travelDate = date;
  }

  const duration = parseDuration(text);
  if (duration) {
    extracted.duration = duration;
  }

  const travelers = parseTravelers(text);
  if (travelers) {
    extracted.travelers = travelers;
  }

  const budget = parseBudget(text);
  if (budget) {
    extracted.budget = budget;
  }

  const transport = mapTransport(text);
  if (transport) {
    extracted.transport = transport;
  }

  const hotel = mapHotel(text);
  if (hotel) {
    extracted.hotel = hotel;
  }

  const preferences = mapPreferences(text);
  if (preferences) {
    extracted.preferences = preferences;
  }

  const specialRequirements = parseSpecialRequirements(text);
  if (specialRequirements) {
    extracted.specialRequirements = specialRequirements;
  }

  if (!hasValue(extracted.from) && lowerText.includes('from')) {
    const fallbackFrom = text.split(/\s+from\s+/i)[1]?.split(/\s+(?:to|for|with|on|by|budget|in|and)/i)[0];
    if (fallbackFrom) {
      extracted.from = fallbackFrom.trim();
    }
  }

  if (hasValue(extracted.destination) && !hasValue(extracted.from) && lowerText.includes('from') && lowerText.indexOf('from') > lowerText.indexOf(extracted.destination.toLowerCase())) {
    const fromFallback = text.substring(lowerText.indexOf('from') + 4).split(/\s+(?:to|for|with|on|by|budget|in|and)/i)[0];
    if (fromFallback) {
      extracted.from = fromFallback.trim();
    }
  }

  return extracted;
};

const extractAnswerForCurrentQuestion = (questionKey, answerText) => {
  const answer = normalizeText(answerText);
  if (!answer) {
    return {};
  }

  const questionExtractors = {
    from: () => {
      const extracted = extractTripDataFromMessage(answer);
      return extracted.from ? { from: extracted.from } : {};
    },
    destination: () => {
      const extracted = extractTripDataFromMessage(answer);
      return extracted.destination ? { destination: extracted.destination } : {};
    },
    travelDate: () => {
      const parsed = parseDate(answer);
      return parsed ? { travelDate: parsed } : {};
    },
    duration: () => {
      const parsed = parseDuration(answer) || (/^(\d+)$/.test(answer) ? answer : '');
      return parsed ? { duration: parsed } : {};
    },
    travelers: () => {
      const parsed = parseTravelers(answer);
      return parsed
        ? { travelers: parsed }
        : (/^\d+$/.test(answer) ? { travelers: answer } : {});
    },
    budget: () => {
      const parsed = parseBudget(answer);
      return parsed ? { budget: parsed } : {};
    },
    preferences: () => {
      const parsed = mapPreferences(answer);
      return parsed ? { preferences: parsed } : {};
    },
    transport: () => {
      const parsed = mapTransport(answer);
      return parsed ? { transport: parsed } : {};
    },
    hotel: () => {
      const parsed = mapHotel(answer);
      return parsed ? { hotel: parsed } : {};
    },
    specialRequirements: () => {
      const parsed = parseSpecialRequirements(answer);
      return parsed ? { specialRequirements: parsed } : {};
    }
  };

  return questionExtractors[questionKey]?.() ?? {};
};

export default function TripPlannerPage() {
  const navigate = useNavigate();
  const bottomRef = useRef(null);
  const answerPendingRef = useRef(false);
  const recognitionRef = useRef(null);

  const [messages, setMessages] = useState([
    {
      id: 1,
      sender: 'assistant',
      text: 'Tell me about the trip you have in mind.'
    }
  ]);
  const [tripData, setTripData] = useState({ ...initialTripData, destination: initialDestination });
  const [currentStep, setCurrentStep] = useState(-1);
  const [inputValue, setInputValue] = useState('');
  const [isListening, setIsListening] = useState(false);
  const [voiceError, setVoiceError] = useState('');
  const [voiceSupported] = useState(() => typeof window !== 'undefined'
    && Boolean(window.SpeechRecognition || window.webkitSpeechRecognition));
  const [isTyping, setIsTyping] = useState(false);
  const [showGenerateButton, setShowGenerateButton] = useState(false);
  const [generateStatus, setGenerateStatus] = useState('');
  const [isGenerating, setIsGenerating] = useState(false);
  const previousResponse = readGeneratedPlanResponse();
  const previousTrip = previousResponse?.trip_data || {};
  const previousRoute = extractTrafficRoute(previousResponse);
  const previewRoute = (
    routeMatchesLocations(previousRoute, tripData.from, tripData.destination) &&
    String(previousTrip.from_location || previousTrip.from || '').trim()
  )
    ? previousRoute
    : null;

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' });
  }, [messages, isTyping, showGenerateButton]);

  useEffect(() => () => {
    recognitionRef.current?.stop();
  }, []);

  const currentQuestion = currentStep >= 0 && currentStep < QUESTION_SEQUENCE.length
    ? QUESTION_SEQUENCE[currentStep]
    : null;

  const getNextMissingFieldIndex = (data) => {
    const nextMissingIndex = QUESTION_SEQUENCE.findIndex(({ key }) => !hasValue(data[key]));
    return nextMissingIndex;
  };

  const finishConversation = () => {
    if (showGenerateButton) {
      return;
    }
    setCurrentStep(QUESTION_SEQUENCE.length);
    setMessages((previousMessages) => [
      ...previousMessages,
      {
        id: Date.now() + 1,
        sender: 'assistant',
        text: "I have the details I need.\nYour travel plans are ready to be generated."
      }
    ]);
    setShowGenerateButton(true);
  };

  const askForNextMissingField = (data) => {
    const nextMissingIndex = getNextMissingFieldIndex(data);

    if (nextMissingIndex === -1) {
      finishConversation();
      return;
    }

    const nextQuestion = QUESTION_SEQUENCE[nextMissingIndex];
    setShowGenerateButton(false);
    setCurrentStep(nextMissingIndex);
    setMessages((previousMessages) => {
      const lastMessage = previousMessages[previousMessages.length - 1];
      if (lastMessage?.sender === 'assistant' && lastMessage.text === nextQuestion.question) {
        return previousMessages;
      }
      return [
        ...previousMessages,
        { id: Date.now() + 2, sender: 'assistant', text: nextQuestion.question }
      ];
    });
  };

  const handleAnswer = (answerText) => {
    const answer = answerText.trim();
    if (!answer || answerPendingRef.current || isTyping || showGenerateButton) {
      return;
    }

    const questionKey = currentQuestion?.key ?? null;
    const extracted = extractTripDataFromMessage(answer);
    const currentField = questionKey
      ? extractAnswerForCurrentQuestion(questionKey, answer)
      : {};
    const answerForCurrentQuestion = questionKey && !hasValue(extracted[questionKey])
      ? { ...extracted, [questionKey]: currentField[questionKey] || answer }
      : extracted;
    const mergedTripData = mergeTripData(tripData, answerForCurrentQuestion);

    answerPendingRef.current = true;
    if (isListening) {
      recognitionRef.current?.stop();
    }
    setIsListening(false);
    setVoiceError('');
    setTripData(mergedTripData);
    setMessages((previousMessages) => [
      ...previousMessages,
      { id: Date.now() + Math.random(), sender: 'user', text: answer }
    ]);
    setInputValue('');
    setIsTyping(true);

    window.setTimeout(() => {
      setIsTyping(false);
      answerPendingRef.current = false;
      askForNextMissingField(mergedTripData);
    }, 500);
  };

  const handleSendMessage = (event) => {
    event.preventDefault();
    const answer = inputValue.trim();

    if (!answer) {
      return;
    }

    handleAnswer(answer);
  };

  const handleQuickReply = (choice) => {
    handleAnswer(choice);
  };

  const handleVoiceInput = () => {
    if (isListening) {
      recognitionRef.current?.stop();
      setIsListening(false);
      return;
    }

    const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!Recognition) {
      setVoiceError('Voice input is not supported in this browser. You can type your answer instead.');
      return;
    }

    const recognition = new Recognition();
    recognitionRef.current = recognition;
    recognition.lang = 'en-US';
    recognition.interimResults = true;
    recognition.continuous = false;
    recognition.onstart = () => {
      setVoiceError('');
      setIsListening(true);
    };
    recognition.onresult = (event) => {
      const transcript = Array.from(event.results)
        .map((result) => result[0]?.transcript || '')
        .join(' ')
        .trim();
      setInputValue(transcript);
    };
    recognition.onerror = (event) => {
      setIsListening(false);
      recognitionRef.current = null;
      setVoiceError(event.error === 'not-allowed'
        ? 'Microphone access was denied. Allow microphone access or type your answer.'
        : 'Voice input could not start. Please try again or type your answer.');
    };
    recognition.onend = () => {
      setIsListening(false);
      recognitionRef.current = null;
    };

    try {
      recognition.start();
    } catch {
      setIsListening(false);
      recognitionRef.current = null;
      setVoiceError('Voice input could not start. Please try again or type your answer.');
    }
  };

  const handleGeneratePlans = async () => {
    if (isGenerating) {
      return;
    }

    const normalizedTripData = {
      from: tripData.from,
      destination: tripData.destination,
      travelDate: tripData.travelDate,
      duration: tripData.duration,
      travelers: tripData.travelers,
      budget: tripData.budget,
      preferences: tripData.preferences,
      transport: tripData.transport,
      hotel: tripData.hotel,
      specialRequirements: tripData.specialRequirements
    };

    try {
      setIsGenerating(true);
      setGenerateStatus('Generating your travel plans...');

      const response = await generateTripPlan(normalizedTripData);

      if (response?.status === 'success') {
        saveGeneratedPlanResponse(response);
        setGenerateStatus('Travel plans generated successfully.');
        window.setTimeout(() => {
          navigate('/plans');
        }, 250);
        return;
      }

      setGenerateStatus(response?.message || 'Unable to generate trip plans right now.');
    } catch (error) {
      const message = error?.message || 'TravelMate AI backend is unavailable. Please start the backend server and try again.';
      setGenerateStatus(message);
    } finally {
      setIsGenerating(false);
    }
  };

  const tripSummary = QUESTION_SEQUENCE
    .filter(({ key }) => hasValue(tripData[key]))
    .map(({ key }) => {
      const value = tripData[key];
      return `${QUESTION_SEQUENCE.find((item) => item.key === key)?.key === 'from' ? 'From' : QUESTION_SEQUENCE.find((item) => item.key === key)?.key === 'destination' ? 'Destination' : QUESTION_SEQUENCE.find((item) => item.key === key)?.key === 'travelDate' ? 'Travel date' : QUESTION_SEQUENCE.find((item) => item.key === key)?.key === 'duration' ? 'Duration' : QUESTION_SEQUENCE.find((item) => item.key === key)?.key === 'travelers' ? 'Travelers' : QUESTION_SEQUENCE.find((item) => item.key === key)?.key === 'budget' ? 'Budget' : QUESTION_SEQUENCE.find((item) => item.key === key)?.key === 'preferences' ? 'Preferences' : QUESTION_SEQUENCE.find((item) => item.key === key)?.key === 'transport' ? 'Transport' : QUESTION_SEQUENCE.find((item) => item.key === key)?.key === 'hotel' ? 'Hotel' : 'Requirements'}: ${value}`;
    });

  return (
    <div className="planner-page">
      <div className="planner-shell">
        <Header subtitle="Travel Concierge" showBack onBack={() => navigate('/')} />

        <div className={`planner-workspace${tripData.from && tripData.destination ? ' has-route-preview' : ''}`}>
          <div className="chat-panel">
            <div className="messages-area">
            {messages.map((message) => (
              <ChatMessage
                key={message.id}
                message={message.text}
                sender={message.sender}
              />
            ))}

            {isTyping ? (
              <div className="typing-row assistant">
                <div className="message-avatar">AI</div>
                <div className="typing-bubble">
                  <span />
                  <span />
                  <span />
                </div>
              </div>
            ) : null}

              <div ref={bottomRef} />
            </div>

            {!showGenerateButton ? (
              <div className="chat-composer">
              {currentQuestion && currentQuestion.choices ? (
                <div className="quick-replies">
                  {currentQuestion.choices.map((choice) => (
                    <button
                      key={choice}
                      type="button"
                      className="quick-reply"
                      disabled={isTyping}
                      onClick={() => handleQuickReply(choice)}
                    >
                      {choice}
                    </button>
                  ))}
                </div>
              ) : null}

              <form className="composer-form" onSubmit={handleSendMessage}>
                <input
                  type="text"
                  value={inputValue}
                  onChange={(event) => setInputValue(event.target.value)}
                  disabled={isTyping}
                  placeholder="Tell me a little about your trip…"
                  className="chat-input"
                  aria-label="Your travel answer"
                />
                <button
                  type="button"
                  className={`voice-input-button${isListening ? ' listening' : ''}`}
                  onClick={handleVoiceInput}
                  disabled={!voiceSupported || isTyping || showGenerateButton}
                  aria-label={isListening ? 'Stop voice input' : 'Start voice input'}
                  aria-pressed={isListening}
                  title={isListening ? 'Stop voice input' : 'Speak your answer'}
                >
                  <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
                    <path d="M12 15a3 3 0 0 0 3-3V6a3 3 0 0 0-6 0v6a3 3 0 0 0 3 3Z" />
                    <path d="M19 11.5a7 7 0 0 1-14 0M12 18.5V22m-4 0h8" />
                  </svg>
                  <span>{isListening ? 'Stop' : 'Speak'}</span>
                </button>
                <button type="submit" className="primary-btn send-button" disabled={isTyping}>
                  Send
                </button>
              </form>
              <p className={`voice-input-status${voiceError ? ' error' : ''}`} role={voiceError ? 'alert' : 'status'}>
                {voiceError || (isListening
                  ? 'Listening… speak your answer, then edit the transcript before sending.'
                  : voiceSupported
                    ? 'You can speak or type. Your transcript stays editable until you send it.'
                    : 'Voice input is not supported in this browser. You can type your answer instead.')}
              </p>
              </div>
            ) : (
              <div className="generate-box">
              {tripSummary.length > 0 ? (
                <div className="generate-status trip-summary-status">
                  Trip summary: {tripSummary.join(' • ')}
                </div>
              ) : null}

              <button
                type="button"
                className="primary-btn generate-button"
                onClick={handleGeneratePlans}
                disabled={isGenerating}
              >
                {isGenerating ? 'Generating your travel plans...' : 'Generate My Trip Plans'}
              </button>

              {generateStatus ? <div className="generate-status">{generateStatus}</div> : null}
              </div>
            )}
          </div>

          {tripData.from && tripData.destination ? (
            <aside className="planner-route-panel">
              <span className="journey-map-kicker">Live route preview</span>
              <p className="planner-route-title">
                {tripData.from} <span aria-hidden="true">→</span> {tripData.destination}
              </p>
                <AsyncJourneyMap
                  origin={tripData.from}
                  destination={tripData.destination}
                  routeData={previewRoute}
                  compact
                />
            </aside>
          ) : null}
        </div>
      </div>
    </div>
  );
}
