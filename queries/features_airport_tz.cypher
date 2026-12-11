// Every airport's IANA time zone (Airport.tz, written by the build), for the local-hour feature. No parameters.
MATCH (a:Airport)
RETURN a.iata AS iata, a.tz AS tz
