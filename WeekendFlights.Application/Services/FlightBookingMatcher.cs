using WeekendFlights.Domain.Entities;

namespace WeekendFlights.Application.Services;

public static class FlightBookingMatcher
{
    public static Flight? FindMatch(Flight stored, IReadOnlyList<Flight> candidates, int adults)
    {
        if (candidates.Count == 0)
            return null;

        if (adults <= 1 && !string.IsNullOrWhiteSpace(stored.KiwiId))
        {
            var byId = candidates.FirstOrDefault(c =>
                string.Equals(c.KiwiId, stored.KiwiId, StringComparison.OrdinalIgnoreCase));
            if (byId?.DeepLink != null)
                return byId;
        }

        var sameAirports = candidates
            .Where(c => SameAirport(c.FlyFrom, stored.FlyFrom) && SameAirport(c.FlyTo, stored.FlyTo))
            .Where(c => !string.IsNullOrWhiteSpace(c.DeepLink))
            .ToList();

        var timed = sameAirports
            .Where(c =>
                SameLocalMinute(c.LocalDeparture, stored.LocalDeparture) &&
                SameOptionalLocalMinute(c.LocalReturnDeparture, stored.LocalReturnDeparture))
            .ToList();

        if (timed.Count > 0)
            return ClosestPrice(stored, timed);

        var outboundOnly = sameAirports
            .Where(c => SameLocalMinute(c.LocalDeparture, stored.LocalDeparture))
            .ToList();
        if (outboundOnly.Count > 0)
            return ClosestPrice(stored, outboundOnly);

        var sameDay = sameAirports
            .Where(c => SameLocalDate(c.LocalDeparture, stored.LocalDeparture) &&
                        SameOptionalLocalDate(c.LocalReturnDeparture, stored.LocalReturnDeparture))
            .ToList();
        if (sameDay.Count == 0)
            return null;

        return sameDay
            .OrderBy(c => Math.Abs((c.LocalDeparture - stored.LocalDeparture).TotalMinutes))
            .ThenBy(c => Math.Abs(DisplayPrice(c) - DisplayPrice(stored)))
            .First();
    }

    private static Flight ClosestPrice(Flight stored, List<Flight> flights) =>
        flights
            .OrderBy(c => Math.Abs(DisplayPrice(c) - DisplayPrice(stored)))
            .ThenBy(c => c.Price)
            .First();

    private static bool SameAirport(string? left, string? right) =>
        string.Equals(left?.Trim(), right?.Trim(), StringComparison.OrdinalIgnoreCase);

    private static bool SameOptionalLocalMinute(DateTime? left, DateTime? right)
    {
        if (left is null || right is null)
            return true;
        return SameLocalMinute(left.Value, right.Value);
    }

    private static bool SameOptionalLocalDate(DateTime? left, DateTime? right)
    {
        if (left is null || right is null)
            return true;
        return SameLocalDate(left.Value, right.Value);
    }

    private static bool SameLocalMinute(DateTime left, DateTime right) =>
        SameLocalDate(left, right) &&
        left.Hour == right.Hour &&
        left.Minute == right.Minute;

    private static bool SameLocalDate(DateTime left, DateTime right) =>
        left.Year == right.Year &&
        left.Month == right.Month &&
        left.Day == right.Day;

    private static double DisplayPrice(Flight flight) =>
        flight.FareAdults > 0 ? (double)flight.FareAdults : flight.Price;
}
