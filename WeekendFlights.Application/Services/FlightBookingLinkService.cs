using Microsoft.Extensions.Logging;
using WeekendFlights.Application.Interfaces;
using WeekendFlights.Application.Models;
using WeekendFlights.Domain.Entities;

namespace WeekendFlights.Application.Services;

public interface IFlightBookingLinkService
{
    Task<string?> ResolveAsync(
        int flightId,
        string? locale,
        int passengers,
        CancellationToken cancellationToken = default);
}

public sealed class FlightBookingLinkService(
    IFlightRepository flightRepository,
    ITequilaApiSearchClient searchApiClient,
    ILogger<FlightBookingLinkService> logger) : IFlightBookingLinkService
{
    public async Task<string?> ResolveAsync(
        int flightId,
        string? locale,
        int passengers,
        CancellationToken cancellationToken = default)
    {
        var flight = await flightRepository.GetByIdAsync(flightId, cancellationToken);
        if (flight is null)
            return null;

        passengers = Math.Clamp(passengers, 1, 9);
        var kiwiLang = KiwiDeepLinkLocalizer.KiwiLang(locale);

        try
        {
            var fresh = await FindFreshDeepLinkAsync(flight, kiwiLang, passengers, cancellationToken);
            if (!string.IsNullOrWhiteSpace(fresh))
            {
                await flightRepository.UpdateDeepLinkAsync(flight.Id, fresh, cancellationToken);
                return KiwiDeepLinkLocalizer.Localize(fresh, locale) ?? fresh;
            }
        }
        catch (Exception ex) when (ex is not OperationCanceledException)
        {
            logger.LogWarning(ex, "Live booking refresh failed for flight {FlightId}", flightId);
        }

        logger.LogInformation(
            "Falling back to Kiwi search for flight {FlightId} {From}-{To}",
            flight.Id, flight.FlyFrom, flight.FlyTo);

        return KiwiDeepLinkLocalizer.BuildSearchFallback(
            flight.FlyFrom,
            flight.FlyTo,
            flight.LocalDeparture,
            flight.LocalReturnDeparture,
            locale,
            passengers,
            flight.DeepLink);
    }

    private async Task<string?> FindFreshDeepLinkAsync(
        Flight flight,
        string kiwiLang,
        int passengers,
        CancellationToken cancellationToken)
    {
        var departDate = flight.LocalDeparture.Date;
        var returnDate = flight.LocalReturnDeparture?.Date ?? departDate;

        var parameters = new FlightSearchParameters
        {
            From = flight.FlyFrom,
            To = flight.FlyTo,
            DateFrom = departDate,
            DateTo = departDate,
            ReturnFrom = flight.LocalReturnDeparture.HasValue ? returnDate : default,
            ReturnTo = flight.LocalReturnDeparture.HasValue ? returnDate : default,
            NightsInDstFrom = flight.NightsInDest,
            NightsInDstTo = flight.NightsInDest,
            Adults = passengers,
            PriceTo = 5000,
            MaxFlyDuration = 24,
            MaxStopOvers = 2,
            Limit = 200,
            Locale = kiwiLang
        };

        var results = await searchApiClient.SearchFlightsAsync(parameters, cancellationToken);
        var match = FlightBookingMatcher.FindMatch(flight, results, passengers);
        return string.IsNullOrWhiteSpace(match?.DeepLink) ? null : match.DeepLink;
    }
}
