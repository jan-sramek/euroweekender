using Microsoft.Extensions.Logging;
using WeekendFlights.Application.Interfaces;
using WeekendFlights.Application.Models;
using WeekendFlights.Domain.Entities;

namespace WeekendFlights.Application.Services;

public interface IFlightBookingLinkService
{
    Task<FlightBookingLinkResult?> ResolveAsync(
        int flightId,
        string? locale,
        int passengers,
        CancellationToken cancellationToken = default);
}

public sealed record FlightBookingLinkResult(string Url, bool ItineraryMatch);

public sealed class FlightBookingLinkService(
    IFlightRepository flightRepository,
    ITequilaApiSearchClient searchApiClient,
    ILogger<FlightBookingLinkService> logger) : IFlightBookingLinkService
{
    public async Task<FlightBookingLinkResult?> ResolveAsync(
        int flightId,
        string? locale,
        int passengers,
        CancellationToken cancellationToken = default)
    {
        var flight = await flightRepository.GetByIdAsync(flightId, cancellationToken);
        if (flight is null)
            return null;

        passengers = Math.Clamp(passengers, 1, 9);

        try
        {
            var fresh = await FindFreshDeepLinkAsync(flight, passengers, cancellationToken);
            if (!string.IsNullOrWhiteSpace(fresh))
            {
                try
                {
                    await flightRepository.UpdateDeepLinkAsync(flight.Id, fresh, cancellationToken);
                }
                catch (Exception ex) when (ex is not OperationCanceledException)
                {
                    logger.LogWarning(ex, "Could not persist refreshed deep link for flight {FlightId}", flightId);
                }

                var localized = KiwiDeepLinkLocalizer.Localize(fresh, locale) ?? fresh;
                return new FlightBookingLinkResult(localized, ItineraryMatch: true);
            }
        }
        catch (Exception ex) when (ex is not OperationCanceledException)
        {
            logger.LogWarning(ex, "Live booking refresh failed for flight {FlightId}", flightId);
        }

        logger.LogInformation(
            "Falling back to Kiwi search for flight {FlightId} {From}-{To}",
            flight.Id, flight.FlyFrom, flight.FlyTo);

        var fallback = KiwiDeepLinkLocalizer.BuildSearchFallback(
            flight.FlyFrom,
            flight.FlyTo,
            flight.LocalDeparture,
            flight.LocalReturnDeparture,
            locale,
            passengers,
            flight.DeepLink);
        return new FlightBookingLinkResult(fallback, ItineraryMatch: false);
    }

    private async Task<string?> FindFreshDeepLinkAsync(
        Flight flight,
        int passengers,
        CancellationToken cancellationToken)
    {
        foreach (var parameters in BuildSearchAttempts(flight, passengers))
        {
            var results = await searchApiClient.SearchFlightsAsync(parameters, cancellationToken);
            logger.LogInformation(
                "Booking refresh search {From}->{To} {Date:yyyy-MM-dd}: {Count} results for flight {FlightId}",
                parameters.From, parameters.To ?? "*", parameters.DateFrom, results.Count, flight.Id);

            var match = FlightBookingMatcher.FindMatch(flight, results, passengers);
            if (!string.IsNullOrWhiteSpace(match?.DeepLink))
                return match.DeepLink;
        }

        return null;
    }

    private static IEnumerable<FlightSearchParameters> BuildSearchAttempts(Flight flight, int passengers)
    {
        var departDate = flight.LocalDeparture.Date;
        var hasReturn = flight.LocalReturnDeparture.HasValue;
        var returnDate = flight.LocalReturnDeparture?.Date ?? departDate;

        FlightSearchParameters Attempt(string from, string? to) => new()
        {
            From = from,
            To = to,
            DateFrom = departDate,
            DateTo = departDate,
            ReturnFrom = hasReturn ? returnDate : default,
            ReturnTo = hasReturn ? returnDate : default,
            NightsInDstFrom = flight.NightsInDest,
            NightsInDstTo = flight.NightsInDest,
            Adults = passengers,
            PriceTo = 5000,
            MaxFlyDuration = 24,
            MaxStopOvers = 2,
            Limit = 250
        };

        var origins = DistinctCodes(flight.FlyFrom, flight.CityCodeFrom);
        var destinations = DistinctCodes(flight.FlyTo, flight.CityCodeTo);

        foreach (var from in origins)
        {
            foreach (var to in destinations)
                yield return Attempt(from, to);

            yield return Attempt(from, null);
        }
    }

    private static List<string> DistinctCodes(params string?[] codes) =>
        codes
            .Where(c => !string.IsNullOrWhiteSpace(c))
            .Select(c => c!.Trim().ToUpperInvariant())
            .Distinct(StringComparer.OrdinalIgnoreCase)
            .ToList();
}
