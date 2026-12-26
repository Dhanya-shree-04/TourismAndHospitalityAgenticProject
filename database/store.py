import json
import os
import tempfile
import threading
from pathlib import Path
from dotenv import load_dotenv

try:
    from pymongo import MongoClient
except ImportError:
    MongoClient = None


load_dotenv()

_LOCK = threading.RLock()
_DATA_FILE = Path(__file__).with_name("trips.json")
_EMERGENCY_FILE = Path(__file__).with_name("emergencies.json")
_MONGO_URI = os.getenv("MONGODB_URI") or os.getenv("MONGO_URI")
_mongo_collection = None

if MongoClient is not None and _MONGO_URI:
    _mongo_client = MongoClient(
        _MONGO_URI,
        serverSelectionTimeoutMS=1000
    )
    _mongo_collection = _mongo_client[
        os.getenv("MONGODB_DATABASE", "tourism")
    ][os.getenv("MONGODB_TRIPS_COLLECTION", "trips")]
_mongo_emergencies = None
if MongoClient is not None and _MONGO_URI:
    _mongo_emergencies = _mongo_client[
        os.getenv("MONGODB_DATABASE", "tourism")
    ][os.getenv("MONGODB_EMERGENCIES_COLLECTION", "emergencies")]


def _to_plain_data(value):
    if hasattr(value, "model_dump"):
        return _to_plain_data(value.model_dump())
    if hasattr(value, "dict") and callable(value.dict):
        return _to_plain_data(value.dict())
    if isinstance(value, dict):
        return {key: _to_plain_data(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_plain_data(item) for item in value]
    return value


def _read_local_records(path):
    if not path.exists():
        return {}

    try:
        with path.open("r", encoding="utf-8") as data_file:
            data = json.load(data_file)
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _write_local_records(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            delete=False
        ) as data_file:
            json.dump(records, data_file, ensure_ascii=False, indent=2)
            temporary_path = data_file.name

        os.replace(temporary_path, path)
    finally:
        if temporary_path and os.path.exists(temporary_path):
            os.unlink(temporary_path)


def save_trip(trip):
    trip_id = trip.get("trip_id")
    if not trip_id:
        raise ValueError("Trip record must include trip_id.")

    record = _to_plain_data(dict(trip))
    record["trip_id"] = str(trip_id)

    if _mongo_collection is not None:
        try:
            _mongo_collection.replace_one(
                {"_id": record["trip_id"]},
                {**record, "_id": record["trip_id"]},
                upsert=True
            )
            return record
        except Exception:
            pass

    with _LOCK:
        trips = _read_local_records(_DATA_FILE)
        trips[record["trip_id"]] = record
        _write_local_records(_DATA_FILE, trips)

    return record


def get_trip(trip_id):
    trip_id = str(trip_id)

    if _mongo_collection is not None:
        try:
            record = _mongo_collection.find_one({"_id": trip_id})
            if record is not None:
                record.pop("_id", None)
                return record
        except Exception:
            pass

    with _LOCK:
        return _read_local_records(_DATA_FILE).get(trip_id)


def update_trip(trip_id, updates):
    trip = get_trip(trip_id)
    if trip is None:
        return None

    trip.update(updates)
    return save_trip(trip)


def save_emergency(emergency):
    emergency_id = emergency.get("emergency_id")
    if not emergency_id:
        raise ValueError("Emergency record must include emergency_id.")

    record = _to_plain_data(dict(emergency))
    if _mongo_emergencies is not None:
        try:
            _mongo_emergencies.replace_one(
                {"_id": emergency_id},
                {**record, "_id": emergency_id},
                upsert=True
            )
            return record
        except Exception:
            pass

    with _LOCK:
        emergencies = _read_local_records(_EMERGENCY_FILE)
        emergencies[emergency_id] = record
        _write_local_records(_EMERGENCY_FILE, emergencies)
    return record