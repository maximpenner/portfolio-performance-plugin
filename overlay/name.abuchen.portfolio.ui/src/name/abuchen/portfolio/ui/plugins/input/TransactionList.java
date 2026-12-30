package name.abuchen.portfolio.ui.plugins.input;

import static name.abuchen.portfolio.ui.plugins.input.JsonValues.amount;
import static name.abuchen.portfolio.ui.plugins.input.JsonValues.date;
import static name.abuchen.portfolio.ui.plugins.input.JsonValues.dateTime;
import static name.abuchen.portfolio.ui.plugins.input.JsonValues.instant;
import static name.abuchen.portfolio.ui.plugins.input.JsonValues.money;
import static name.abuchen.portfolio.ui.plugins.input.JsonValues.shares;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;

import name.abuchen.portfolio.model.Account;
import name.abuchen.portfolio.model.AccountTransaction;
import name.abuchen.portfolio.model.Client;
import name.abuchen.portfolio.model.CrossEntry;
import name.abuchen.portfolio.model.Portfolio;
import name.abuchen.portfolio.model.PortfolioTransaction;
import name.abuchen.portfolio.model.Transaction;
import name.abuchen.portfolio.model.TransactionPair;

/**
 * The transactions as the user sees them: one entry per purchase, sale or
 * transfer, although two records are stored for each of them. Which of the
 * two records stands for the event is decided by
 * {@link Client#getAllTransactions()}: the one of the securities account for
 * a purchase or sale, the one of the sending side for a transfer. The entry
 * names both sides, so a script has no need to look at the other record.
 */
@SuppressWarnings("nls")
/* package */ final class TransactionList
{
    private TransactionList()
    {
    }

    /** Oldest first. */
    /* package */ static JsonArray of(Client client)
    {
        List<TransactionPair<?>> pairs = new ArrayList<>(client.getAllTransactions());

        // most transactions have no time of day: of those of one day, the
        // ones of the cash accounts come first, so that money is there before
        // it is spent. The sort is stable and keeps the order of the file
        // otherwise.
        Comparator<TransactionPair<?>> byMoment = Comparator.comparing(pair -> pair.getTransaction().getDateTime());
        pairs.sort(byMoment.thenComparing(TransactionPair::isPortfolioTransaction));

        JsonArray array = new JsonArray();
        for (TransactionPair<?> pair : pairs)
            array.add(entry(pair));
        return array;
    }

    private static JsonObject entry(TransactionPair<?> pair)
    {
        Transaction transaction = pair.getTransaction();

        JsonObject json = new JsonObject();
        json.addProperty("uuid", transaction.getUUID());
        json.addProperty("type", type(transaction));
        json.addProperty("dateTime", dateTime(transaction.getDateTime()));
        json.addProperty("currency", transaction.getCurrencyCode());
        json.add("amount", amount(transaction.getAmount()));

        if (transaction.getShares() != 0)
            json.add("shares", shares(transaction.getShares()));
        if (transaction.getSecurity() != null)
            json.addProperty("security", transaction.getSecurity().getUUID());

        addOwners(json, pair);

        // stored with a time of day, which carries no information
        if (transaction instanceof AccountTransaction booking && booking.getExDate() != null)
            json.addProperty("exDate", date(booking.getExDate().toLocalDate()));

        json.add("units", ModelSections.units(transaction));
        json.addProperty("note", transaction.getNote());
        json.addProperty("source", transaction.getSource());
        json.addProperty("updatedAt", instant(transaction.getUpdatedAt()));

        return json;
    }

    /**
     * "account" and "portfolio" are where the transaction took place; a
     * purchase or sale has both. "targetAccount" or "targetPortfolio" is
     * where a transfer went to.
     */
    private static void addOwners(JsonObject json, TransactionPair<?> pair)
    {
        Transaction transaction = pair.getTransaction();
        CrossEntry crossEntry = transaction.getCrossEntry();

        Object owner = pair.getOwner();
        Object otherOwner = crossEntry != null ? crossEntry.getCrossOwner(transaction) : null;

        if (owner instanceof Account account)
        {
            json.addProperty("account", account.getUUID());

            if (otherOwner instanceof Account target)
            {
                json.addProperty("targetAccount", target.getUUID());

                // what arrived, if it is another amount or in another currency
                Transaction received = crossEntry.getCrossTransaction(transaction);
                if (received != null && !received.getMonetaryAmount().equals(transaction.getMonetaryAmount()))
                    json.add("targetAmount", money(received.getMonetaryAmount()));
            }
        }
        else if (owner instanceof Portfolio portfolio)
        {
            json.addProperty("portfolio", portfolio.getUUID());

            if (otherOwner instanceof Account account)
                json.addProperty("account", account.getUUID());
            else if (otherOwner instanceof Portfolio target)
                json.addProperty("targetPortfolio", target.getUUID());
        }
    }

    /**
     * One set of names for both kinds of accounts; the names of the JSON
     * export of the application. A type that a later version adds keeps the
     * name it has there.
     */
    /* package */ static String type(Transaction transaction)
    {
        if (transaction instanceof AccountTransaction booking)
        {
            return switch (booking.getType())
            {
                case DIVIDENDS -> "DIVIDEND";
                case FEES -> "FEE";
                case FEES_REFUND -> "FEE_REFUND";
                case TAXES -> "TAX";
                case BUY -> "PURCHASE";
                case SELL -> "SALE";
                case TRANSFER_IN, TRANSFER_OUT -> "CASH_TRANSFER";
                // DEPOSIT, REMOVAL, INTEREST, INTEREST_CHARGE, TAX_REFUND
                default -> booking.getType().name();
            };
        }

        if (transaction instanceof PortfolioTransaction booking)
        {
            return switch (booking.getType())
            {
                case BUY -> "PURCHASE";
                case SELL -> "SALE";
                case TRANSFER_IN, TRANSFER_OUT -> "SECURITY_TRANSFER";
                case DELIVERY_INBOUND -> "INBOUND_DELIVERY";
                case DELIVERY_OUTBOUND -> "OUTBOUND_DELIVERY";
                default -> booking.getType().name();
            };
        }

        throw new IllegalArgumentException(transaction.getClass().getName());
    }
}
